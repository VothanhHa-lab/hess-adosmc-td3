#!/usr/bin/env python3
"""The six tier-1 laws of Table 4 on WLTC extra-high x1.0 (Table S32): 3 observer gains x 3 noise seeds, 54 runs.

Run from outer_loop_study/results:  python ../scripts/x13_wltc_extra_high.py
Finished runs in x13_wltc_extra_high.jsonl are skipped. These runs were made after the design lock and selected nothing."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r1_common import *

ASMC = dict(as_eps=.25, as_gam=1e4, phi0=.5)
LAWS = {"A-DO-SMC, scaled layer": (3, dict(phi0=0.0)), "DOB-AG, 1.75 V layer": (3, dict(phi0=1.75)), "DOB-AG, 0.5 V layer": (3, dict(phi0=.5)),
        "DO-ASMC, initial": (4, ASMC), "DO-ASMC, tuned": (4, {**ASMC, "as_gam": 1e3}), "DO-ASMC, bounded": (4, {**ASMC, "as_kmax": 1200., "as_taus": .002})}
JOBS = {(n, l, s): dict(ctrl=c, item="wltc_extrahigh_3", scale=1.0, lam=l, seed=s, ov=o) for n, (c, o) in LAWS.items() for l in LAMS for s in (101, 102, 103)}

if __name__ == "__main__":
    D = run_all(list(JOBS.values()), "x13_wltc_extra_high")
    for n in LAWS:
        for l in LAMS:
            r = [D[key(JOBS[n, l, s])] for s in (101, 102, 103)]
            print(f"{n:24s} lam {l:3.0f}", *(f"{k} {np.mean([x[k] for x in r]):.4f}" for k in ("max_dev_V", "rms_e_V", "rms_du_A", "sat_frac")))
