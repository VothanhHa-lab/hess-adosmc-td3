#!/usr/bin/env python3
"""Revision R1: tier-1 baselines.

(1) Sizing on the TRAINING cycles only, over the whole admissible observer-gain range:
    k_s,wide = 1.1 * max |D_tilde| over 4 cycles x lambda in {100, 250, 800} 1/s (A-DO-SMC, seed 101,
    1 ms logging, t > 0.2 s), rounded up to 100 V/s. Same rule as k_s,hi in tier1_m3.py.
(2) Test items x lambda x seeds 101-103 for: PI, DOB-PI (linear, same observer and poles),
    DO-SMC low / high / wide-range gain, robust MPC, A-DO-SMC. Fixed supervisor.
Output: data/processed/r1_tier1_baselines.json
"""
import copy, json, math, os, sys
from multiprocessing import Pool
import numpy as np, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from hess.cycles import cycle_profile  # noqa: E402
from hess.env import run_episode  # noqa: E402
from hess.params import CTRL_ADOSMC, CTRL_DOBPI, CTRL_DOSMC, CTRL_MPC, CTRL_PI  # noqa: E402
from hess.supervisors import FixedSupervisor  # noqa: E402

CFG = yaml.safe_load(open(os.path.join(ROOT, "configs", "submitted_law.yaml")))
KP = CFG["control"]["ks"]["value"] / CFG["control"]["phi"]["value"]
LAMS = (100.0, 250.0, 800.0)
OUT = os.path.join(ROOT, "data", "processed", "r1_tier1_baselines.json")


def run(a):
    tag, ctrl, item, scale, lam, seed, ov = a
    cfg = copy.deepcopy(CFG); cfg["control"]["lam"]["value"] = lam
    le = 20 if seed == 101 else 0
    ep, s = run_episode(cfg, ctrl, cycle_profile(item, cfg, ROOT), FixedSupervisor(cfg), seed=seed,
                        log_every=le, overrides={"load_scale": scale, **ov}, n_sub=5)
    if le and ctrl != CTRL_PI:
        d = ep.log_dict(); m = d["t"] > 0.2
        Dt = np.abs(d["Dtrue"] - d["Dhat"])[m]
        s["Dtilde_max"] = float(Dt.max())
        if ctrl in (CTRL_DOSMC, CTRL_ADOSMC):
            s["cond_minratio"] = float((d["ks"][m] / np.maximum(Dt, 1e-9)).min())
    return tag, item, scale, lam, seed, s


def main():
    out = {"kprime": KP, "lams": LAMS, "results": {}}
    with Pool(6) as pool:
        tr = pool.map(run, [("train", CTRL_ADOSMC, c, 1.0, l, 101, {}) for c in CFG["cycles"]["train"] for l in LAMS])
        out["train_Dtilde_max"] = {f"{r[1]}|{r[3]:g}": r[5]["Dtilde_max"] for r in tr}
        kw = 100.0 * math.ceil(1.1 * max(out["train_Dtilde_max"].values()) / 100.0)
        khi = 100.0 * math.ceil(1.1 * max(v for k, v in out["train_Dtilde_max"].items() if k.endswith("|250")) / 100.0)
        out["ks_hi"], out["ks_wide"] = khi, kw
        print("ks_hi", khi, "ks_wide", kw, out["train_Dtilde_max"], flush=True)
        C = [("PI", CTRL_PI, {}), ("DOB-PI", CTRL_DOBPI, {}), ("DO-SMC low", CTRL_DOSMC, {}),
             ("DO-SMC high", CTRL_DOSMC, {"ks": khi, "phi": khi / KP}),
             ("DO-SMC wide", CTRL_DOSMC, {"ks": kw, "phi": kw / KP}),
             ("MPC", CTRL_MPC, {}), ("A-DO-SMC", CTRL_ADOSMC, {})]
        jobs = [(t, c, it, float(sc), l, sd, ov) for t, c, ov in C for it, sc in CFG["agent"]["test_set"]
                for l in LAMS for sd in (101, 102, 103)]
        for t, it, sc, l, sd, s in pool.imap_unordered(run, jobs):
            out["results"].setdefault(t, {}).setdefault(f"{it}x{sc}", {}).setdefault(f"{l:g}", {})[str(sd)] = s
    json.dump(out, open(OUT, "w"), indent=1, default=float)
    for it in out["results"]["PI"]:
        for l in ("100", "250", "800"):
            print(f"\n{it} lam={l}")
            for t, _, _ in C:
                r = out["results"][t][it][l]
                g = lambda k: np.mean([v[k] for v in r.values()])
                print(f"  {t:12s} max|e| {g('max_dev_V'):8.4f}  rms {g('rms_e_V'):.5f}  sat {100*g('sat_frac'):.3f}%  "
                      f"outside {int(sum(v['outside_layer_n'] for v in r.values()))}  rmin {r['101'].get('cond_minratio', float('nan')):.3f}")


if __name__ == "__main__":
    main()
