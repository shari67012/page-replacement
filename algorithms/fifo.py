# algorithms/fifo.py
from collections import deque
from typing import Optional

class FIFO:

    def __init__(self, num_frames: int):
        self.num_frames = num_frames
        self.queue = deque()   # 載入順序
        self.resident = set()  

    def reset(self) -> None:
        self.queue.clear()
        self.resident.clear()

    def on_access(self, page: int, is_write: bool) -> Optional[int]:
        if page in self.resident:     # 命中：不動
            return None
        if len(self.resident) >= self.num_frames:   # 已滿：回傳queue頭
            return self.queue[0]
        return None

    def on_load(self, page: int, is_write: bool) -> None:
        # 新載入：page加入 resident 與 queue 尾
        self.resident.add(page)
        self.queue.append(page)

    def on_evict(self, page: int) -> None:
        # 淘汰：移出 resident 與 queue 頭
        self.resident.remove(page)
        self.queue.popleft()
