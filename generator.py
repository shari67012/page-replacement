# generator.py — minimal, aligned with main.py
from typing import List, Tuple
import random

def gen_random(n: int = 300000, max_page: int = 1500, seed: int = 7) -> List[int]:
    assert max_page >= 1
    rng = random.Random(seed)
    return [rng.randint(1, max_page) for _ in range(n)] #每次在 [1, 1500] 隨機選一頁


def gen_locality(n: int = 300000,
                 max_page: int = 1500,
                 window_size: int = 50,
                 block_len: int = 1000,
                 seed: int = 17) -> List[int]:
    """
    Locality：
      - 以固定長度 block_len 為一個區間
      - 區間內只在連續視窗 [base, base+window_size-1] 均勻取樣
      - 區間結束就切換到新視窗
    """
    assert 1 <= window_size <= max_page
    assert block_len >= 1

    rng = random.Random(seed)
    refs: List[int] = []
    remaining = n

    def new_window_base() -> int:
        return rng.randint(1, max_page - window_size + 1) #隨機選取樣區的下界

    base = new_window_base() 
    while remaining > 0:
        take = min(block_len, remaining)
        for _ in range(take):
            refs.append(base + rng.randint(0, window_size - 1))
        remaining -= take
        if remaining > 0:
            base = new_window_base()
    return refs


def gen_custom(n: int = 300000,
               max_page: int = 1500,
               phases: Tuple[Tuple[int, int], ...] = ((1, 170), (500, 170), (1000, 170)),
               phase_len: int = 20000,
               rare_jump_prob: float = 0.002,
               seed: int = 27) -> List[int]:
    """
    Custom: 輪流在三個熱區取樣；以極小機率做全域跳躍。
    """
    assert max_page >= 2 and all(1 <= b <= max_page for b, _ in phases)
    rng = random.Random(seed)

    refs: List[int] = []
    total = 0
    idx = 0
    while total < n:
        base, window = phases[idx % len(phases)]
        window = min(window, max_page)
        base = min(base, max_page - window + 1)

        run = min(phase_len, n - total)
        for _ in range(run):
            if rng.random() < rare_jump_prob:
                refs.append(rng.randint(1, max_page)) #全域跳躍
            else:
                refs.append(base + rng.randint(0, window - 1)) #熱區裡挑page
        total += run
        idx += 1
    return refs
