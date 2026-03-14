from collections import deque
from typing import Optional, Dict, Set

class NBF_CF:

    def __init__(self, num_frames: int, protect_k: int = 10):
        self.num_frames = num_frames
        self.protect_k = max(1, int(protect_k))
        self.resident: Set[int] = set()
        self.newborns: deque[int] = deque()  # 最近載入的序列（右端為最新）
        self.age: Dict[int, int] = {}        # page -> 載入時刻
        self.clock = 0
        self.sim = None  # 讀取 dirty 用

    def attach_simulator(self, sim): self.sim = sim

    def reset(self):
        self.resident.clear()
        self.newborns.clear()
        self.age.clear()
        self.clock = 0

    # hooks
    def on_access(self, page: int, is_write: bool) -> Optional[int]:
        self.clock += 1
        if page in self.resident:
            return None
        return self._choose_victim()

    def on_load(self, page: int, is_write: bool):
        self.resident.add(page)
        self.age[page] = self.clock
        try: self.newborns.remove(page) #避免重複加入newborns
        except ValueError: pass
        self.newborns.append(page)
        while len(self.newborns) > self.protect_k:
            self.newborns.popleft()

    def on_evict(self, page: int):
        self.resident.discard(page)
        self.age.pop(page, None)
        try: self.newborns.remove(page)
        except ValueError: pass

    def _choose_victim(self) -> Optional[int]:
        # 還有空位就不需要 victim
        if len(self.resident) < self.num_frames:
            return None

        # 受保護集合：取「仍在記憶體」的 newborns，並保證至少留 1 候選
        protected = [p for p in self.newborns if p in self.resident]
        k_eff = min(len(protected), max(0, len(self.resident) - 1))
        protected_set = set(protected[-k_eff:])

        candidates = [p for p in self.resident if p not in protected_set]
        if not candidates:
            return None

        prot_list = list(protected_set)
        # 最近距離（以頁號差作為距離度量）
        def nearest_dist_to_protected(p: int) -> int:
            if not prot_list:
                return 0
            return min(abs(p - q) for q in prot_list)

        # 讀 dirty bit
        def is_dirty(p: int) -> int:
            if not self.sim:
                return 0
            meta = self.sim.page_table.get(p)
            return 1 if (meta and meta.get("dirty", 0) == 1) else 0

        # 先挑乾淨候選；若沒有就用全部
        clean_cands = [p for p in candidates if is_dirty(p) == 0]
        pool = clean_cands if clean_cands else candidates

        # 從 pool 中挑：距離最遠；平手 → age 較小（較早載入）
        best, best_key = None, None
        for p in pool:
            dist = nearest_dist_to_protected(p)
            key = (-dist, self.age.get(p, 0))  # 距離越大越好 → -dist 越小越優；age 越小越老
            if best is None or key < best_key:
                best, best_key = p, key
        return best
