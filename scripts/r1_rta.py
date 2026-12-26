#!/usr/bin/env python3
"""Revision R1: runtime-assurance (RTA) switch in front of tier 2.

Rule. Each decision, v_low(vb) = max(v1 bound, sqrt(v_pow^2 + 2 E_res/Csc)) is the lower bound already
used by filter v2 (ratings and a training-set statistic). If the SC voltage falls below v_low + margin,
the supervisor's output is replaced by the fallback theta_fb = (tau_b,min, nominal v_sc,ref, nominal
lambda) until the SC voltage exceeds v_low + margin + hyst. Small tau_b hands the load to the battery;
the nominal target recharges the SC.

Design protocol (written before any run of this script):
  * margin in {0, 10, 20, 30, 40} V, hyst = 5 V, chosen on the TRAINING cycles only, load scale
    {1.0, 1.2, 1.4}, noise seed 101, filter-v2 agents 11/22/33;
  * choose the smallest margin with zero saturated samples in all runs in which the FIXED supervisor
    has none; if no margin achieves that, the one with the fewest saturated samples (ties: smallest);
  * US06 and the other published test cycles were already known when the switch was designed, so results
    on them are "development-informed"; only cycles never used before count as independent evidence.

    python scripts/r1_rta.py design [--nproc 3]   -> data/processed/r1_rta_design.json
"""
import argparse, json, os, sys
from multiprocessing import Pool
import numpy as np, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src")); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from hess.cycles import cycle_profile  # noqa: E402
from hess.env import run_episode  # noqa: E402
from hess.params import CTRL_ADOSMC  # noqa: E402
from hess.supervisors import FixedSupervisor, SafetyFilter  # noqa: E402

CFG = yaml.safe_load(open(os.path.join(ROOT, "configs", "nominal.yaml")))
MARGINS = (0.0, 10.0, 20.0, 30.0, 40.0)
SCALES = (1.0, 1.2, 1.4)
HYST = 5.0


class RTASupervisor:
    """Wraps any supervisor (learned, rule, predictive) without changing it."""

    def __init__(self, cfg, inner, margin, hyst=HYST):
        self.inner, self.margin, self.hyst = inner, margin, hyst
        self.f = SafetyFilter(cfg, True, 2)
        th = FixedSupervisor(cfg).theta
        self.fb = np.array([cfg["agent"]["tau_range"][0], th[1], th[2]])
        self.name = f"{getattr(inner, 'name', 'sup')}+rta"

    def reset(self):
        self.inner.reset(); self.on = False; self.n = self.n_on = self.n_switch = 0

    def v_low(self, vb):
        self.f.project(self.fb, self.fb, vb)
        return self.f.v_lo_last

    def decide(self, obs, info):
        th, a = self.inner.decide(obs, info)
        v = self.v_low(info["vb"]) + self.margin
        was = self.on
        self.on = info["vsc"] < (v + self.hyst if self.on else v)
        self.n += 1; self.n_on += self.on; self.n_switch += (self.on and not was)
        if self.on:
            th = self.fb.copy()
            if hasattr(self.inner, "prev"):
                self.inner.prev = th.copy()      # rate limits restart from the applied parameters
        return th, a


def run(a):
    from evaluate import make_sup
    kind, seed_tr, margin, item, scale, seed = a
    sup = make_sup(CFG, kind, f"td3_filterv2_seed{seed_tr}")
    if margin is not None:
        sup = RTASupervisor(CFG, sup, margin)
    _, s = run_episode(CFG, CTRL_ADOSMC, cycle_profile(item, CFG, ROOT), sup, seed=seed,
                       overrides={"load_scale": scale}, n_sub=5)
    if margin is not None:
        s["rta_on_frac"] = sup.n_on / max(sup.n, 1); s["rta_switches"] = int(sup.n_switch)
    return a, s


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["design"])
    ap.add_argument("--nproc", type=int, default=3); n = ap.parse_args().nproc
    tr = CFG["cycles"]["train"]
    jobs = [("fixed", 0, None, c, sc, 101) for c in tr for sc in SCALES]
    jobs += [("filterv2", s, m, c, sc, 101) for s in (11, 22, 33) for m in (None,) + MARGINS for c in tr for sc in SCALES]
    keys = ("sat_frac", "max_dev_V", "vsc_min_V", "ib_rms_A", "status", "rta_on_frac", "rta_switches")
    rows = []
    with Pool(n) as p:
        for a, s in p.imap_unordered(run, jobs):
            rows.append({**dict(zip(("kind", "agent", "margin", "item", "scale", "seed"), a)), **{k: s[k] for k in keys if k in s}})
    ok = {(r["item"], r["scale"]) for r in rows if r["kind"] == "fixed" and r["sat_frac"] == 0}
    tot = {}
    for m in (None,) + MARGINS:
        q = [r for r in rows if r["kind"] != "fixed" and r["margin"] == m and (r["item"], r["scale"]) in ok]
        tot[str(m)] = {"n": len(q), "runs_with_sat": sum(r["sat_frac"] > 0 for r in q), "sum_sat": sum(r["sat_frac"] for r in q),
                       "mean_ib_rms": float(np.mean([r["ib_rms_A"] for r in q])), "mean_on": float(np.mean([r.get("rta_on_frac", 0) for r in q]))}
    best = min(MARGINS, key=lambda m: (tot[str(m)]["sum_sat"], m))
    json.dump({"hyst": HYST, "fixed_feasible": sorted(ok), "summary": tot, "selected_margin": best, "rows": rows},
              open(os.path.join(ROOT, "data", "processed", "r1_rta_design.json"), "w"), indent=1, default=float)
    for k, v in tot.items():
        print(k, v)
    print("fixed-feasible items:", len(ok), "of", len(tr) * len(SCALES), "| selected margin", best)


if __name__ == "__main__":
    main()
