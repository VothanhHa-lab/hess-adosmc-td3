#!/usr/bin/env python3
"""Supplementary traction-power limit (Table S24): US06 x1.1 and x1.0, proposed tier-1 law, kernel new_cycles/src_D.

    python scripts/power_limit.py <supervisor> <D> <seed> <load scale>        one run, printed as JSON
    python scripts/power_limit.py check                                       four runs compared with the stored files
supervisor: fixed, td3_33, td3_110, mpcv. D: assumed ESR divided by true ESR, 0 = no limit. seed 0: no measurement noise.
Stored results: results/power_limit/*.csv. Tried after the design lock; not part of the proposed method."""
import csv, json, os, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "new_cycles", "src_D")); import hess  # noqa: E401,E402  (the kernel with the limit must be loaded first)
sys.path.insert(1, os.path.join(ROOT, "scripts"))
from hess.env import Episode  # noqa: E402
from hess.cycles import cycle_profile  # noqa: E402
from evaluate import CFG, make_sup  # noqa: E402

assert "src_D" in hess.__file__ and "src_D" in sys.modules["hess.env"].__file__
SUP = {"fixed": ("fixed", None), "mpcv": ("mpcv", None), "td3_33": ("filterv2", "td3_filterv2_seed33"), "td3_110": ("filterv2", "td3_filterv2_seed110")}


def one(name, d, seed, scale):
    cfg = yaml.safe_load(open(CFG, encoding="utf-8")); sup = make_sup(cfg, *SUP[name]); ov = {"lim_d": float(d), "load_scale": float(scale), **({} if seed else {"sig_v": 0., "sig_i": 0.})}
    ep = Episode(cfg, 3, cycle_profile("us06", cfg, ROOT), seed or 101, overrides=ov); sup.reset(); obs = ep.obs()
    while ep.dec < ep.ndec and ep.status == 0: obs, *_ = ep.step(sup.decide(obs, ep.info())[0])
    s, b = ep.summary(), ep.blk
    return {"max_dev_V": s["max_dev_V"], "ib_rms_A": s["ib_rms_A"], "sat_frac": s["sat_frac"], "n_viol": int(b[5]), "min_ratio": float(b[6]), "Ecut_kJ": float(b[9]) / 1e3, "Pcut_kW": float(b[10]) / 1e3, "tcut_s": float(b[11])}


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        st = {(r["sup"], float(r["D"]), int(r["seed"]), r["scale"]): r for f in ("with_noise.csv", "esr_mismatch.csv") for r in csv.DictReader(open(os.path.join(ROOT, "results", "power_limit", f)))}
        for k in (("fixed", 1., 101, "1.1"), ("td3_33", 1., 102, "1.1"), ("td3_110", 1., 101, "1.1"), ("mpcv", 2., 101, "1.1")):
            r = one(*k); print(k, {m: round(v, 5) for m, v in r.items()}, "| largest difference", f"{max(abs(v - float(st[k][m])) for m, v in r.items()):.1e}", flush=True)
    elif len(sys.argv) == 5: print(json.dumps(one(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]), indent=1))
    else: sys.exit(__doc__)
