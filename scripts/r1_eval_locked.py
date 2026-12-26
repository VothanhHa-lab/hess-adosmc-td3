#!/usr/bin/env python3
"""Revision R1: locked evaluation of (a) the seven additional TD3 + filter v2 agents and (b) the RTA switch on all ten agents.

`lock` writes data/processed/r1_design_lock.json (time, sha256 of code, configs, agents, RTA margin, metrics) and refuses to
overwrite it. `run` checks every hash before the first run. Nothing is tuned on these results. The published test cycles were
known when the RTA and the tier-1 law (phi0 = 1.75 V, nominal lam = 150) were chosen, and tier-1 / non-learning runs on them had been seen, so nothing here is independent evidence for those choices. The test cycles were known when the RTA was designed, so (b) is development-informed; (a) uses the unchanged training and selection procedure.
"""
import glob, hashlib, json, os, sys, time
from multiprocessing import Pool
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src")); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from hess.cycles import cycle_profile  # noqa: E402
from hess.env import run_episode  # noqa: E402
from hess.params import CTRL_ADOSMC  # noqa: E402
from evaluate import make_sup  # noqa: E402
from r1_rta import CFG, HYST, RTASupervisor  # noqa: E402
PROC = os.path.join(ROOT, "data", "processed"); LOCK = os.path.join(PROC, "r1_design_lock.json"); PART = os.path.join(PROC, "r1_eval_locked.jsonl")
OLD, NEW = (11, 22, 33), (44, 55, 66, 77, 88, 99, 110)
MARGIN = json.load(open(os.path.join(PROC, "r1_rta_design.json")))["selected_margin"]
KEYS = ("status", "sat_frac", "max_dev_V", "rms_e_V", "vsc_min_V", "ib_rms_A", "t_e5_s", "t_e50_s", "t_end_s", "outside_layer_n")


def files():
    F = glob.glob(os.path.join(ROOT, "src/hess/*.py")) + glob.glob(os.path.join(ROOT, "configs/*.yaml")) + glob.glob(os.path.join(ROOT, "data/cycles/*.csv"))
    F += [os.path.join(ROOT, "scripts", x) for x in ("evaluate.py", "r1_rta.py", "r1_eval_locked.py")] + [os.path.join(ROOT, f"data/agents/td3_filterv2_seed{s}_best.npz") for s in OLD + NEW]
    F += glob.glob(os.path.join(ROOT, "data/agents/td3_*filter_seed*_best.npz")) + [os.path.join(PROC, x) for x in ("mpc_ems_selection.json", "validation_baselines.json", "r1_rta_design.json")]
    return {os.path.relpath(f, ROOT): hashlib.sha256(open(f, "rb").read()).hexdigest() for f in sorted(F)}


def one(j):
    s_tr, m, item, scale, seed, ts, du = j
    sup = make_sup(CFG, "filterv2", f"td3_filterv2_seed{s_tr}")
    if m is not None:
        sup = RTASupervisor(CFG, sup, m)
    _, s = run_episode(CFG, CTRL_ADOSMC, cycle_profile(item, CFG, ROOT), sup, seed=seed, overrides={"load_scale": scale}, n_sub=5, t_start=ts, duration=(du or None))
    r = {k: s[k] for k in KEYS}
    if m is not None:
        r["rta_on_frac"] = sup.n_on / max(sup.n, 1); r["rta_switches"] = int(sup.n_switch)
    return j, r


def main():
    T = [(c, float(x), sd, 0.0, 0.0) for c, x in CFG["agent"]["test_set"] for sd in (101, 102, 103)] + [(c, float(x), 101, float(a), float(b)) for c, x, a, b in CFG["agent"]["extra_test_set"]]
    if sys.argv[1] == "lock":
        assert not os.path.exists(LOCK), "already locked"
        json.dump({"locked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "rta": {"margin_V": MARGIN, "hyst_V": HYST}, "agents": OLD + NEW, "items": T,
                   "primary": ["runs with sat_frac > 0", "max|e|", "ib_rms_A", "vsc_min_V", "rta_on_frac"], "sha256": files()}, open(LOCK, "w"), indent=1)
        print("locked", len(files()), "files, margin", MARGIN); return
    L = json.load(open(LOCK)); assert L["sha256"] == files() and L["rta"]["margin_V"] == MARGIN, "design changed after the lock"
    J = [(s, m, *t) for s in OLD + NEW for m in (None, MARGIN) for t in T]
    done = {tuple(json.loads(l)["j"]) for l in open(PART)} if os.path.exists(PART) else set()
    todo = sorted((j for j in J if j not in done), key=lambda j: -cycle_len(j))
    print(len(J), "runs,", len(todo), "to do", flush=True)
    with Pool(int(os.environ.get("R1_PROCS", 5))) as p, open(PART, "a") as f:
        for i, (j, r) in enumerate(p.imap_unordered(one, todo)):
            f.write(json.dumps({"j": j, "r": r}, default=float) + "\n"); f.flush()
            if i % 20 == 0: print(i + 1, "/", len(todo), flush=True)
    R = {tuple(x["j"]): x["r"] for x in map(json.loads, open(PART))}
    old = json.load(open(os.path.join(PROC, "eval_results.json")))["results"]
    dif = [abs(R[s, None, *t]["max_dev_V"] - old[f"A-DO-SMC + TD3 + filter v2 [s{s}]"][f"{t[0]}x{t[1]}"][str(t[2])]["max_dev_V"]) for s in OLD for t in T[:15]]
    print("regression vs published runs, max |diff| max|e| (V):", max(dif))
    json.dump({"note": __doc__, "locked_at": L["locked_at"], "regression_max_diff_V": max(dif), "runs": [dict(zip(("agent", "margin", "item", "scale", "seed", "t_start", "dur"), j), **r) for j, r in R.items()]}, open(os.path.join(PROC, "r1_eval_locked.json"), "w"), indent=1)
    for m in (None, MARGIN):
        for s in OLD + NEW:
            q = [R[s, m, *t] for t in T[:15]]; x = [R[s, m, *t] for t in T[15:]]
            print("RTA" if m is not None else "  -", s, f"deficit {sum(r['sat_frac'] > 0 for r in q)}/15 extra {sum(r['sat_frac'] > 0 for r in x)}/3  max|e| {max(r['max_dev_V'] for r in q):.2f}  ib {np.mean([r['ib_rms_A'] for r in q]):.2f}  vcmin {min(r['vsc_min_V'] for r in q):.1f}  on {np.mean([r.get('rta_on_frac', 0) for r in q]):.3f}", {r["status"] for r in q + x})


def cycle_len(j):
    return {"wmtc_all": 1800, "ftpmc1b": 1800, "longHaulDriveCycle": 1200, "us06": 600}.get(j[2], 400)


if __name__ == "__main__":
    main()
