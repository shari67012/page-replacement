import os, csv, argparse, random
from typing import List, Dict

from simulator import Simulator
from generator import gen_random, gen_locality, gen_custom
from algorithms.fifo import FIFO
from algorithms.opt import Optimal 
from algorithms.arb8 import ARB8
from algorithms.nbf_cf import NBF_CF

FRAMES_LIST = [30, 60, 90, 120, 150]
ALGOS = ("FIFO", "OPT", "ARB8", "NBF_CF")
DEFAULT_N = 300000
DEFAULT_MAX_PAGE = 1500
DEFAULT_WRITE_PROB = 0.5

def build_refs(name: str, n: int, max_page: int, seed: int) -> List[int]:
    if name == "random":
        return gen_random(n=n, max_page=max_page, seed=seed)
    if name == "locality":
        return gen_locality(n=n, max_page=max_page,
                            window_size=200, block_len=1000, seed=seed)
    if name == "custom":
        return gen_custom(n=n, max_page=max_page, phase_len=20000, seed=seed)
    raise ValueError(name)

def attach_writes(refs: List[int], write_prob: float, seed: int) -> List[int]:
    rng = random.Random(seed)
    return [1 if rng.random() < write_prob else 0 for _ in refs]

def make_algo(algo_name: str, frames: int, refs: List[int]):
    name = algo_name.upper()
    if name == "FIFO":
        return FIFO(num_frames=frames)
    if name == "OPT":
        return Optimal(num_frames=frames, references=refs)
    if name == "ARB8":
        return ARB8(num_frames=frames)
    if name == "NBF_CF":
        return NBF_CF(num_frames=frames, protect_k=frames * 0.1)
    raise ValueError(algo_name)

def run_one(algo_name: str, frames: int, refs: List[int], writes: List[int], *, write_prob: float, rng_seed: int) -> Dict[str, int]:
    sim = Simulator(num_frames=frames, write_prob=write_prob, rng_seed=rng_seed)
    algo = make_algo(algo_name, frames, refs)
    sim.attach_algorithm(algo)
    if hasattr(algo, "attach_simulator"):
        algo.attach_simulator(sim)

    sim.reset()
    for p, w in zip(refs, writes):
        sim.access(p, force_write=bool(w))
    s = sim.stats

    return {
        "algorithm": algo_name,
        "frames": frames,
        "page_faults": s.page_faults,
        "interrupts": s.interrupts,
        "disk_writes": s.disk_writes,
        "cost": s.interrupts + s.disk_writes,
    }

def write_csv(path: str, rows: List[Dict[str, int]]):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    keys = ["algorithm", "frames", "page_faults", "interrupts", "disk_writes", "cost"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader(); w.writerows(rows)

def write_refs_csv(path: str, refs: List[int], writes: List[int]):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["idx", "page", "is_write"])
        for i, (p, ww) in enumerate(zip(refs, writes)):
            w.writerow([i, p, ww])

def parse_args():
    p = argparse.ArgumentParser(description="FIFO / OPT / ARB8 / NBF10_CF：輸出 refs和write與統計CSV")
    p.add_argument("--frames", type=int, nargs="+", default=FRAMES_LIST)
    p.add_argument("-N", "--length", type=int, default=DEFAULT_N)
    p.add_argument("--max_page", type=int, default=DEFAULT_MAX_PAGE)
    p.add_argument("--seed_random", type=int, default=7)
    p.add_argument("--seed_locality", type=int, default=17)
    p.add_argument("--seed_custom", type=int, default=27)
    p.add_argument("--write_prob", type=float, default=DEFAULT_WRITE_PROB)
    p.add_argument("--write_seed", type=int, default=99)
    p.add_argument("--rng_seed", type=int, default=42)
    return p.parse_args()

def main():
    args = parse_args()

    ref_sets: Dict[str, List[int]] = {
        "random":   build_refs("random",   args.length, args.max_page, args.seed_random),
        "locality": build_refs("locality", args.length, args.max_page, args.seed_locality),
        "custom":   build_refs("custom",   args.length, args.max_page, args.seed_custom),
    }

    writes_sets: Dict[str, List[int]] = {}
    for i, (name, refs) in enumerate(ref_sets.items()):
        writes = attach_writes(refs, args.write_prob, args.write_seed + i)
        writes_sets[name] = writes
        write_refs_csv(f"outputs/refs_{name}.csv", refs, writes)
        print(f"[OK] outputs/refs_{name}.csv  (len={len(refs)}, write_prob={args.write_prob})")

    for name, refs in ref_sets.items():
        rows: List[Dict[str, int]] = []
        writes = writes_sets[name]
        for algo in ALGOS:
            for f in args.frames:
                r = run_one(algo, f, refs, writes, write_prob=args.write_prob, rng_seed=args.rng_seed)
                rows.append(r)
                print(f"[{name}] {algo:8s} frames={f:>3}  faults={r['page_faults']:>7}  "
                      f"intr={r['interrupts']:>7}  writes={r['disk_writes']:>6}  cost={r['cost']:>7}")
        out_path = f"outputs/fifo_opt_arb_cf_{name}.csv"
        write_csv(out_path, rows)
        print(f"[OK] {name} → {out_path}  (含 {', '.join(ALGOS)})")

    print("已寫出 3 份 refs CSV 與 3 份統計 CSV 到 outputs/。")

if __name__ == "__main__":
    main()
