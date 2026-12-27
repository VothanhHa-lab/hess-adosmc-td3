#!/usr/bin/env python3
"""Revision R1: DO-SMC with the conditional integration of A-DO-SMC (integral frozen for |s| > phi).

The submitted DO-SMC only has saturation anti-windup. This script reruns every configuration whose trajectory left
the layer in r1_tier1_baselines.json (elsewhere the condition never acts), on the same items and seeds, plus one
noise-free pair, and reruns three submitted runs as a regression check.
Output: data/processed/r1_dosmc_ci.json (runs cached in r1_dosmc_ci.jsonl)
"""
import json, os
os.environ.setdefault("HESS_CONFIG", "submitted_law.yaml")      # configuration these runs were made with
from r1_common import CFG, LAMS, PROC, key, run_all

B = json.load(open(os.path.join(PROC, "r1_tier1_baselines.json")))
KP = B["kprime"]
GAIN = {"DO-SMC low": 120.0, "DO-SMC high": B["ks_hi"], "DO-SMC wide": B["ks_wide"]}


def job(t, it, sc, l, sd, ci, noise=True):
    ov = {"ks": GAIN[t], "phi": GAIN[t] / KP, "ci_dosmc": ci}
    if not noise:
        ov.update(sig_v=0.0, sig_i=0.0)
    return dict(ctrl=1, item=it, scale=float(sc), lam=l, seed=sd, ov=ov)


def main():
    J = {}
    for t in GAIN:
        for it, sc in CFG["agent"]["test_set"]:
            for l in LAMS:
                R = B["results"][t][f"{it}x{sc}"][f"{l:g}"]
                if sum(v["outside_layer_n"] for v in R.values()):
                    for sd in (101, 102, 103):
                        J[t, f"{it}x{sc}", f"{l:g}", str(sd)] = job(t, it, sc, l, sd, 1.0)
    reg = [(t, "us06x1.0", l, "101") for t, l in (("DO-SMC high", "100"), ("DO-SMC low", "250"), ("DO-SMC wide", "800"))]
    RJ = {k: job(k[0], "us06", 1.0, float(k[2]), 101, 0.0) for k in reg}
    NJ = {c: job("DO-SMC high", "us06", 1.0, 100.0, 101, float(c), noise=False) for c in (0, 1)}
    done = run_all(list(RJ.values()) + list(NJ.values()) + list(J.values()), "r1_dosmc_ci")
    for k, j in RJ.items():
        a, b = done[key(j)], B["results"][k[0]][k[1]][k[2]][k[3]]
        print("regression", k, a["max_dev_V"] == b["max_dev_V"], a["rms_e_V"] == b["rms_e_V"])
        assert abs(a["max_dev_V"] - b["max_dev_V"]) < 1e-9
    out = {"note": __doc__, "noise_free": {str(c): done[key(j)] for c, j in NJ.items()}, "ci": {}}
    for (t, i, l, sd), j in J.items():
        out["ci"].setdefault(t, {}).setdefault(i, {}).setdefault(l, {})[sd] = done[key(j)]
    json.dump(out, open(os.path.join(PROC, "r1_dosmc_ci.json"), "w"), indent=1)
    print("noise-free", {c: (r["max_dev_V"], r["rms_e_V"], r["outside_layer_n"]) for c, r in out["noise_free"].items()})
    for t in out["ci"]:
        for i in out["ci"][t]:
            for l, r in out["ci"][t][i].items():
                g = lambda R, k: sum(v[k] for v in R.values()) / 3
                o = B["results"][t][i][l]
                print(f"{t:12s} {i:20s} {l:>4s}  max|e| {g(o,'max_dev_V'):7.3f} -> {g(r,'max_dev_V'):7.3f}  rms {g(o,'rms_e_V'):.4f} -> {g(r,'rms_e_V'):.4f}  outside layer {3*g(o,'outside_layer_n'):.0f} -> {3*g(r,'outside_layer_n'):.0f} {set(v['status'] for v in r.values())}")


if __name__ == "__main__":
    main()
