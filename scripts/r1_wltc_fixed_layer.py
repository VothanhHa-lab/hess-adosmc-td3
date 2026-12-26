#!/usr/bin/env python3
"""Revision R1: WLTC runs of the fixed-layer variants vs DOB-PI. Parameters are those already selected on NREL13 (seed 101)
in r1_tradeoff.json; nothing is selected here. Output: data/processed/r1_wltc_fixed_layer.json"""
import json, os
os.environ.setdefault("HESS_CONFIG", "submitted_law.yaml")      # configuration these runs were made with
import numpy as np
from r1_common import CFG, LAMS, PROC, key, run_all
T = json.load(open(os.path.join(PROC, "r1_tradeoff.json")))
NAMES = ("DOB-PI", "A-DO-GS", "A-DO-SMC-FL"); SD = (101, 102, 103)

def main():
    items = [(i, float(s)) for i, s in CFG["agent"]["test_set"] if i.startswith("wltc")]
    J = {(b, n, f"{i}x{s:g}", f"{l:g}", sd): dict(ctrl=T["selected"][f"{n}|{b}"]["ctrl"], ov=T["selected"][f"{n}|{b}"]["ov"], item=i, scale=s, lam=l, seed=sd)
         for b in ("low", "high") for n in NAMES for i, s in items for l in LAMS for sd in SD}
    D = run_all(list(J.values()), "r1_wltc_fixed_layer")
    json.dump({"note": __doc__, "runs": [{"budget": k[0], "name": k[1], "item": k[2], "lam": k[3], "seed": k[4], "job": j, "res": D[key(j)]} for k, j in J.items()]},
              open(os.path.join(PROC, "r1_wltc_fixed_layer.json"), "w"), indent=1)
    print("status", {D[key(j)]["status"] for j in J.values()}, "sat max", max(D[key(j)]["sat_frac"] for j in J.values()))
    for b in ("low", "high"):
        for i in sorted({k[2] for k in J}):
            for l in ("100", "250", "800"):
                g = lambda n, f: np.array([D[key(J[b, n, i, l, s])][f] for s in SD])
                print(b, i, l, " | ".join(f"{n}: max {g(n,'max_dev_V').max():.3f} [{g(n,'max_dev_V').min():.3f}] rms {g(n,'rms_e_V').mean():.4f} du {g(n,'rms_du_A').mean():.3f}" for n in NAMES), flush=True)

if __name__ == "__main__":
    main()
