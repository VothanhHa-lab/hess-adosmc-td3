#!/usr/bin/env python3
"""Terminal-voltage study repeated with the final law and agents 11, 22, 33 and 110 (same job() as r1_vsc_terminal.py). Post-hoc test, not used for any design choice.
Output: data/processed/r1_vsc_chot.json"""
import json, os
from multiprocessing import Pool
from r1_vsc_terminal import PROC, job
if __name__ == "__main__":
    S = [("Fixed supervisor", "fixed", None)] + [(f"Agent {g} + filter", "filterv2", f"td3_filterv2_seed{g}") for g in (11, 22, 33, 110)]
    J = [(*s, sc, m) for s in S for sc in (1.0, 1.1) for m in (("base", "prec_ir") if s[1] == "fixed" else ("base", "prec_ir", "esr_floor"))]
    with Pool(5) as p: R = p.map(job, J, chunksize=1)
    json.dump(R, open(os.path.join(PROC, "r1_vsc_chot.json"), "w"), indent=1, default=float, ensure_ascii=False)
