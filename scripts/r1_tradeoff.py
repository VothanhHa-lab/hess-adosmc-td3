#!/usr/bin/env python3
"""Revision R1: does the saturated sliding term buy anything over DOB-PI?

Common to all designs: NDO, c_v = 100 1/s, saturation, anti-windup, delay, noise. Families (one free parameter each):
  DOB-PI       k' (constant slope, linear)
  A-DO-SMC-FL  phi0 (fixed layer, slope k_s(t)/phi0, saturated outside |s| > phi0)
  A-DO-GS      phi0 (same scheduled slope k_s(t)/phi0 WITHOUT saturation: linear gain scheduling)
  A-DO-SMC     k' (submitted scaled layer; identical to DOB-PI while |s| <= phi_s)
  MPC          k' (offset-free tightened MPC, LQR weights fitted to the poles -c_v, -k')
  DO-ASMC      eps_s, gamma, K_max, tau_s and either phi0 or a scaled layer K/k'
SELECTION RULE (fixed before any test run): training cycle NREL13 only (largest observer error), seed 101,
lambda in {100, 250, 800}. Among the parameters that keep, for every lambda, no saturation, no failed run and
RMS du(lambda) <= budget(lambda) * 1.02, take the smallest geometric mean over lambda of max|e|.
  budget "low"  = RMS du of the submitted A-DO-SMC (scaled layer, k' = 240)
  budget "high" = RMS du of A-DO-SMC with the submitted fixed layer phi0 = 0.5 V
The choice is then checked for saturation/failure on the three other training cycles.
DO-ASMC (4 parameters) uses two stages of the same rule: all grid points on the 54 s window of NREL13 with the largest
load slope (175.89-229.89 s, budgets taken in the same window), then the 10 best per budget on the whole of NREL13.
TEST: US06 x1.0 and x1.1, lambda in {100, 250, 800}, seeds 101-103.
Usage: r1_tradeoff.py [train|asmc|test|all]      Output: data/processed/r1_tradeoff.json
"""
import itertools, sys, os
os.environ.setdefault("HESS_CONFIG", "submitted_law.yaml")      # configuration these runs were made with
from r1_common import *  # noqa: F401,F403
from r1_common import CFG, LAMS, PROC, json, key, np, os, run_all

PHI = 0.5
KPS = [240, 300, 400, 550, 750, 1000, 1125, 1250, 1500, 2000, 2500, 3000, 4000, 5000, 6500, 8000]
PH0 = [0.1, 0.175, 0.25, 0.35, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0]
lin = lambda k: {"phi": PHI, "ks": PHI * k}          # k' = ks/phi; k_min stays 120 V/s


def fam():
    F = {"DOB-PI": [(5, lin(k)) for k in KPS],
         "A-DO-SMC": [(3, lin(k)) for k in (240, 1125, 2500)],
         "A-DO-SMC-FL": [(3, {"phi0": x}) for x in PH0],
         "A-DO-GS": [(3, {"phi0": x, "nosat": 1}) for x in PH0],
         "MPC": [(2, lin(k)) for k in (240, 400, 750, 1000, 1125, 1250, 1500, 2500)]}
    A = []
    for eps, gam in itertools.product((0.125, 0.25, 0.5, 1.0, 2.0), (3e2, 1e3, 3e3, 1e4, 3e4)):
        for prot in ({}, {"as_kmax": 1200.0, "as_taus": 0.002}, {"as_kmax": 2600.0, "as_taus": 0.002}):
            if not prot and gam > 1e4:
                continue
            for lay in ({"phi0": 0.25}, {"phi0": 0.5}, {"phi0": 1.0}, {"phi0": 2.0}, {"phi0": 0.0}):
                A.append((4, {"as_eps": eps, "as_gam": gam, **prot, **lay}))
    F["DO-ASMC"] = A
    return F


WIN = {"t_start": 175.89, "duration": 54.0}      # both windows start where P_L crosses zero: no start-up transient


WINT = {"t_start": 267.7, "duration": 40.0}      # US06 window with the largest transient (298.5-302.5 s), reporting only


def J(c, item, scale, lam, seed, win=False):
    j = {"ctrl": c[0], "item": item, "scale": scale, "lam": lam, "seed": seed, "ov": c[1]}
    return {**j, "win": win if isinstance(win, dict) else WIN} if win else j


def rank(done, F, win=False, item="NREL13"):
    """{family|budget: [(J, candidate), ...] sorted}, only candidates that satisfy the rule."""
    g = lambda c, l: done[key(J(c, item, 1.0, l, 101, win))]
    ref = {"low": (3, lin(240)), "high": (3, {"phi0": 0.5})}
    bud = {b: {l: g(c, l)["rms_du_A"] for l in LAMS} for b, c in ref.items()}
    out = {}
    for f, cs in F.items():
        for b in bud:
            ok = []
            for c in cs:
                if key(J(c, item, 1.0, LAMS[0], 101, win)) not in done:
                    continue
                r = [g(c, l) for l in LAMS]
                if any(x["status"] != "ok" or x["sat_frac"] > 0 for x in r):
                    continue
                if any(x["rms_du_A"] > 1.02 * bud[b][l] for x, l in zip(r, LAMS)):
                    continue
                ok.append((float(np.exp(np.mean([np.log(x["max_dev_V"]) for x in r]))), c))
            out[f"{f}|{b}"] = sorted(ok, key=lambda x: x[0])
    return bud, out


def select(done, F):
    bud, rk = rank(done, F)
    return bud, {k: ({"J_V": v[0][0], "ctrl": v[0][1][0], "ov": v[0][1][1], "n_admissible": len(v)} if v else None) for k, v in rk.items()}


def main(mode):
    F = fam()
    main_f = [f for f in F if f != "DO-ASMC"]
    tr = [J(c, "NREL13", 1.0, l, 101) for f in main_f for c in F[f] for l in LAMS]
    if mode in ("train", "all"):
        run_all(tr, "r1_tradeoff_runs")
    if mode == "asmc":                      # large grid, lowest priority
        ref = [(3, lin(240)), (3, {"phi0": 0.5})]
        d1 = run_all([J(c, "NREL13", 1.0, l, 101, True) for c in ref + F["DO-ASMC"] for l in LAMS], "r1_tradeoff_runs")
        _, rk = rank(d1, {"DO-ASMC": F["DO-ASMC"]}, win=True)
        top = [c for v in rk.values() for _, c in v[:10]] + [(4, {"as_eps": .25, "as_gam": 1e3, "phi0": .5}),
              (4, {"as_eps": .25, "as_gam": 1e4, "phi0": .5, "as_kmax": 1200.0, "as_taus": 0.002})]
        run_all([J(c, "NREL13", 1.0, l, 101) for c in top for l in LAMS], "r1_tradeoff_runs")
    done = run_all([], "r1_tradeoff_runs")
    bud, sel = select(done, F)
    print(json.dumps({"budget": bud, "sel": sel}, indent=1))
    if mode in ("test", "all"):
        cs = [(3, lin(240)), (3, {"phi0": 0.5}), (3, {"phi0": 0.5, "nosat": 1}), (5, lin(240)), (2, lin(240)),
              (4, {"as_eps": .25, "as_gam": 1e4, "phi0": .5}), (4, {"as_eps": .25, "as_gam": 1e3, "phi0": .5}),
              (4, {"as_eps": .25, "as_gam": 1e4, "phi0": .5, "as_kmax": 1200.0, "as_taus": 0.002})]
        cs += [(s["ctrl"], s["ov"]) for s in sel.values() if s]
        jobs = [J(c, o, 1.0, l, 101) for s in sel.values() if s for c in [(s["ctrl"], s["ov"])]
                for o in ("udds", "hwfet", "TSDC_tripno_42648_cycle") for l in LAMS]
        jobs = [J(c, "us06", sc, l, sd) for c in cs for sc in (1.0, 1.1) for l in LAMS for sd in (101, 102, 103)] + jobs
        # command activity inside the hardest transient window (RMS du of a whole cycle is dominated by steady-state noise)
        jobs += [J(c, "us06", 1.0, l, sd, WINT) for c in cs for l in LAMS for sd in (101, 102, 103)]
        # curves on the test cycle (reported for information only, never used for the choice)
        jobs += [J(c, "us06", 1.0, l, 101) for f in ("DOB-PI", "A-DO-SMC-FL", "A-DO-GS") for c in F[f] for l in LAMS]
        done = run_all(jobs, "r1_tradeoff_runs")
    json.dump({"rule": __doc__, "budget_rms_du_A": bud, "selected": sel, "families": F,
               "runs": [{"job": json.loads(k), "res": v} for k, v in done.items()]},
              open(os.path.join(PROC, "r1_tradeoff.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
