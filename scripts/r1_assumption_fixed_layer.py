#!/usr/bin/env python3
"""Revision R1: direct check of Assumption 1 for the fixed-layer law (phi0 = 3 V): |D~| <= beta*eps + delta, delta < k_min.
Since k_s = k_min + beta*eps, delta* = max(|D~| - k_s) + k_min. Five test items x lambda, noise seeds 101-103 plus one noise-free
run each, 1 ms log, t > 0.2 s (same protocol as Table A2). Verification only, nothing is tuned.
Output: data/processed/r1_assumption_fixed_layer.json"""
import copy, json, os
os.environ.setdefault("HESS_CONFIG", "submitted_law.yaml")      # configuration these runs were made with
from multiprocessing import Pool
import numpy as np
from r1_common import CFG, LAMS, PROC, ROOT, FixedSupervisor, cycle_profile, run_episode
PHI0 = json.load(open(os.path.join(PROC, "r1_tradeoff.json")))["selected"]["A-DO-SMC-FL|low"]["ov"]["phi0"]
KMIN = CFG["control"]["k_min"]["value"]

def one(j):
    it, sc, l, sd = j
    cfg = copy.deepcopy(CFG); cfg["control"]["lam"]["value"] = l
    ov = {"load_scale": sc, "phi0": PHI0}
    if sd == 0: ov.update(sig_v=0.0, sig_i=0.0)
    ep, s = run_episode(cfg, 3, cycle_profile(it, cfg, ROOT), FixedSupervisor(cfg), seed=sd or 101, log_every=20, overrides=ov, n_sub=5)
    d = ep.log_dict(); m = d["t"] > 0.2; Dt = np.abs(d["Dtrue"] - d["Dhat"])[m]; ks = d["ks"][m]
    return {"item": it, "scale": sc, "lam": l, "seed": sd, "n": int(m.sum()), "viol": int((Dt >= ks).sum()), "delta_star": float((Dt - ks).max() + KMIN),
            "r_min": float((ks / np.maximum(Dt, 1e-9)).min()), "ks_med": float(np.median(ks)), "ks_max": float(ks.max()), "Dt_max": float(Dt.max()),
            "outside": s["outside_layer_n"], "max_dev_V": s["max_dev_V"], "sat": s["sat_frac"]}

if __name__ == "__main__":
    J = [(i, float(s), l, sd) for i, s in CFG["agent"]["test_set"] for l in LAMS for sd in (0, 101, 102, 103)]
    with Pool(4) as p: R = p.map(one, J, chunksize=1)
    json.dump({"note": __doc__, "phi0": PHI0, "runs": R}, open(os.path.join(PROC, "r1_assumption_fixed_layer.json"), "w"), indent=1)
    for l in LAMS:
        for noisy in (0, 1):
            q = [r for r in R if r["lam"] == l and bool(r["seed"]) == bool(noisy)]
            print(l, "noise" if noisy else "clean", "runs", len(q), "viol runs", sum(r["viol"] > 0 for r in q), "samples", sum(r["viol"] for r in q), "/", sum(r["n"] for r in q),
                  "delta*", round(max(r["delta_star"] for r in q), 1), "rmin", round(min(r["r_min"] for r in q), 3), "outside", max(r["outside"] for r in q), "ks med", round(np.median([r["ks_med"] for r in q])), "ks max", round(max(r["ks_max"] for r in q)), "e", round(max(r["max_dev_V"] for r in q), 2))
