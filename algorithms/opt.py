from typing import Optional, Dict, List, Set
from collections import defaultdict, deque

INF = 10**18 #無窮大

class Optimal:

    def __init__(self, num_frames: int, references: List[int]):
        self.num_frames = num_frames
        self.references = references
        self.time = -1  # 每次 on_access 時 +1
        self.resident: Set[int] = set()
        # page -> deque of future indices
        self.future_pos: Dict[int, deque] = defaultdict(deque)
        for idx, p in enumerate(references):
            self.future_pos[p].append(idx)

    def reset(self) -> None:
        self.time = -1
        self.resident.clear()
        # 重新建 future_pos（允許多次 run）
        self.future_pos.clear()
        for idx, p in enumerate(self.references):
            self.future_pos[p].append(idx)

    def _advance_time_and_consume(self, page: int) -> None:
        """時間 +1 並消耗該 page 在當前 time 的索引。"""
        self.time += 1
        q = self.future_pos.get(page)
        if q and q[0] == self.time:
            q.popleft()

    def _next_use(self, page: int) -> int:
        q = self.future_pos.get(page)
        return q[0] if q else INF

    def on_access(self, page: int, is_write: bool) -> Optional[int]:
        # 推進時間並消耗當前 access
        self._advance_time_and_consume(page)

        # 命中：不需 victim
        if page in self.resident:
            return None

        # 未命中且已滿：挑未來最晚才會再用到的頁
        if len(self.resident) >= self.num_frames:
            worst_page = None
            worst_when = -1
            for r in self.resident:
                nxt = self._next_use(r)
                if nxt > worst_when:
                    worst_when = nxt
                    worst_page = r
            return worst_page
        return None

    def on_load(self, page: int, is_write: bool) -> None:
        self.resident.add(page)

    def on_evict(self, page: int) -> None:
        self.resident.discard(page)
