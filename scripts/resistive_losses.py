#!/usr/bin/env python3
"""Resistive losses of the two source branches (Table S7), from the 10 ms logs of noise seed 101 written by scripts/evaluate.py.

    python scripts/resistive_losses.py [folder with the logs, default data/raw/eval]

Battery branch: (R0 + r_b) i_b^2; supercapacitor branch: (R_esr + r_sc) i_sc^2. Switching, core and drive-unit losses are not modelled.
The logs are not in the repository. The result is stored in data/processed/resistive_losses.json (Wh)."""
import json, os, sys
import numpy as np, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = os.path.join(ROOT, "data", "processed")
RAW = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "raw", "eval")
E = json.load(open(os.path.join(P, "eval_results.json")))["results"]
pl = {k: v["value"] for k, v in yaml.safe_load(open(os.path.join(ROOT, "configs", "nominal.yaml"), encoding="utf-8"))["plant"].items()}
KEYS = ("us06x1.0", "wltc_high_3bx1.0", "wltc_extrahigh_3x1.0", "xtra:wmtc_allx1.0", "xtra:ftpmc1bx1.0")
SUP = ["fixed", "rule", "MPC-EMS (persistence)"] + [f"TD3 + filter v2 [s{a}]" for a in (11, 22, 33)]
out = {}
for k in KEYS:
    for n in SUP:
        d = np.load(os.path.join(RAW, E["A-DO-SMC + " + n][k]["101"]["raw"] + ".npz")); dt = np.gradient(d["t"])
        out.setdefault(k, {})[n] = {"battery_Wh": float((pl["R0b"] + pl["rb"]) * (d["iLb"] ** 2 * dt).sum() / 3600), "sc_Wh": float((pl["Resr"] + pl["rsc"]) * (d["iLsc"] ** 2 * dt).sum() / 3600)}
json.dump({"noise_seed": 101, "losses": out}, open(os.path.join(P, "resistive_losses.json"), "w"), indent=1); print(json.dumps(out, indent=1))
