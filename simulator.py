# simulator.py — no-base version
from typing import List, Dict, Optional
from stats import Stats
import random

class Simulator:

    def __init__(self, num_frames: int, write_prob: float = 0.1, rng_seed: Optional[int] = None):
        assert num_frames > 0
        self.num_frames = num_frames
        self.write_prob = write_prob
        self.frames: List[Optional[int]] = [None] * num_frames          
        self.page_table: Dict[int, Dict[str, int]] = {}                 
        self.stats = Stats()
        self.algo = None                                                
        self.rng = random.Random(rng_seed)


    def attach_algorithm(self, algo) -> None:
        assert getattr(algo, "num_frames", None) == self.num_frames, "algo.num_frames 不符"
        self.algo = algo

    def reset(self) -> None:
        self.frames = [None] * self.num_frames
        self.page_table.clear()
        self.stats = Stats()
        if self.algo and hasattr(self.algo, "reset"):
            self.algo.reset()

    def run(self, references: List[int]) -> Stats:
        assert self.algo is not None, "Attach an algorithm first"
        self.reset()
        for p in references:
            self.access(p)
        return self.stats

    def _is_hit(self, page: int) -> bool: #檢查page有沒有在page table
        return page in self.page_table

    def _find_free_frame(self) -> Optional[int]: #找空frame
        for i, p in enumerate(self.frames):
            if p is None:
                return i
        return None

    def access(self, page: int, force_write: Optional[bool] = None) -> None:
        assert self.algo is not None, "Algorithm not attached"

        is_write = bool(force_write)

        # 命中
        if self._is_hit(page):
            if is_write:
                self.page_table[page]["dirty"] = 1
            self.algo.on_access(page, is_write)
            return

        # page fault
        self.stats.page_faults += 1
        self.stats.interrupts += 1

        victim = self.algo.on_access(page, is_write)

        free_idx = self._find_free_frame()
        if free_idx is not None:
            # 直接載入
            self.frames[free_idx] = page
            self.page_table[page] = {"frame": free_idx, "dirty": 1 if is_write else 0}
            self.algo.on_load(page, is_write)
            return

        # 需要淘汰
        assert victim is not None, "No free frame and algorithm didn't provide a victim"
        vmeta = self.page_table.get(victim)
        assert vmeta is not None, f"Victim page {victim} not in page_table"
        vframe = vmeta["frame"]

        # Dirty victim：再加一次 interrupts，並記寫回
        if vmeta["dirty"] == 1:
            self.stats.interrupts += 1
            self.stats.disk_writes += 1

        # 通知演算法 / 真正換頁
        self.algo.on_evict(victim)
        self.frames[vframe] = page
        del self.page_table[victim]
        self.page_table[page] = {"frame": vframe, "dirty": 1 if is_write else 0}
        self.algo.on_load(page, is_write)
