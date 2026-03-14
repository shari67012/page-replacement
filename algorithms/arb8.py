from typing import Optional, Dict, Set

class ARB8:

    def __init__(self, num_frames: int):
        self.num_frames = num_frames
        self.resident: Set[int] = set()
        self.age: Dict[int, int] = {}  # page -> 8-bit 整數（0..255）

    def reset(self) -> None:
        self.resident.clear()
        self.age.clear()

    def _aging_tick(self) -> None:
        # 所有在駐頁右移 1 bit（保留 8 位）
        for p in list(self.resident):
            self.age[p] = (self.age.get(p, 0) >> 1) & 0xFF

    def on_access(self, page: int, is_write: bool) -> Optional[int]:
        # 每次存取先 aging
        self._aging_tick()

        # 命中：最高位設 1
        if page in self.resident:
            self.age[page] = (self.age.get(page, 0) | 0x80) & 0xFF
            return None

        # 未命中且已滿：挑 age 最小者為 victim
        if len(self.resident) >= self.num_frames:
            return min(self.resident, key=lambda p: self.age.get(p, 0))

        # 未滿：不需 victim
        return None

    def on_load(self, page: int, is_write: bool) -> None:
        self.resident.add(page)
        self.age[page] = (self.age.get(page, 0) | 0x80) & 0xFF

    def on_evict(self, page: int) -> None:
        self.resident.discard(page)
        self.age.pop(page, None)
