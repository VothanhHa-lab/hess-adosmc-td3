#!/usr/bin/env python3
"""Shared helpers of the revision-R1 tier-1 studies: resumable parallel runner (max. 3 processes)."""
import copy, json, os, sys, time
from multiprocessing import Pool
import numpy as np, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from hess.cycles import cycle_profile  # noqa: E402
from hess.env import run_episode  # noqa: E402
from hess.supervisors import FixedSupervisor  # noqa: E402

CFG = yaml.safe_load(open(os.path.join(ROOT, "configs", os.environ.get("HESS_CONFIG", "nominal.yaml")), encoding="utf-8"))
PROC = os.path.join(ROOT, "data", "processed")
LAMS = (100.0, 250.0, 800.0)
KEEP = ("status", "max_dev_V", "rms_e_V", "rms_du_A", "sat_frac", "outside_layer_n", "outside_layer_frac",
        "ks_mean_Vps", "vdc_min_V", "vdc_max_V", "t_e5_s", "t_e50_s", "t_end_s", "ib_rms_A", "vsc_min_V")


def key(j):
    return json.dumps(j, sort_keys=True)


def one(j):
    """j = dict(ctrl, item, scale, lam, seed, ov, [le])."""
    cfg = copy.deepcopy(CFG); cfg["control"]["lam"]["value"] = j["lam"]
    t0 = time.time()
    try:
        ep, s = run_episode(cfg, j["ctrl"], cycle_profile(j["item"], cfg, ROOT), FixedSupervisor(cfg), seed=j["seed"],
                            log_every=j.get("le", 0), overrides={"load_scale": j["scale"], **j["ov"]}, n_sub=5, **j.get("win", {}))
    except np.linalg.LinAlgError as ex:      # box-QP failure in a diverged MPC run is a result, not a crash
        return key(j), {"status": f"FAILED({ex})", "max_dev_V": float("nan"), "wall_s": time.time() - t0}
    r = {k: s[k] for k in KEEP}
    if j.get("le"):
        d = ep.log_dict(); m = d["t"] > 0.2
        Dt = np.abs(d["Dtrue"] - d["Dhat"])[m]
        r["Dtilde_max"] = float(Dt.max()); r["ks_max"] = float(d["ks"][m].max())
        r["rmin"] = float((d["ks"][m] / np.maximum(Dt, 1e-9)).min())
    r["wall_s"] = time.time() - t0
    return key(j), r


def run_all(jobs, name, procs=int(os.environ.get("R1_PROCS", 3))):
    """Runs the missing jobs, appends each result to data/processed/<name>.jsonl, returns {key: result}."""
    part = os.path.join(PROC, name + ".jsonl"); done = {}
    if os.path.exists(part):
        for line in open(part):
            r = json.loads(line); done[r["k"]] = r["r"]
    todo, seen = [], set()
    for j in jobs:
        if key(j) not in done and key(j) not in seen:
            seen.add(key(j)); todo.append(j)
    print(f"[{name}] {len(jobs)} jobs, {len(todo)} to run", flush=True)
    if todo:
        with Pool(procs) as pool, open(part, "a") as f:
            for i, (k, r) in enumerate(pool.imap_unordered(one, todo, chunksize=1)):
                f.write(json.dumps({"k": k, "r": r}, default=float) + "\n"); f.flush(); done[k] = r
                if i % 10 == 0:
                    print(f"[{name}] {i+1}/{len(todo)}", flush=True)
    return done
