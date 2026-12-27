"""(a) 45 pairs: proposed law vs the same scheduled gain without saturation (nosat). (b) random supervisor through filter v2 on US06, reaching condition at every
50 us sample, seeds 101-103: load x1.0, x1.1, and x1.1 starting at vsc0 = 215 V."""
import json, sys
import r1_tang1_chot as T
from hess.env import run_episode
from hess.supervisors import SafetyFilter
np = T.np; C = T.C
class Rand:
    def __init__(s, cfg, sd): s.f = SafetyFilter(cfg, True, 2); s.t0 = T.FixedSupervisor(cfg).theta.copy(); s.sd = sd
    def reset(s): s.prev = s.t0.copy(); s.r = np.random.default_rng(1000 + s.sd); s.L = []
    def decide(s, o, info): s.prev = s.f(s.prev, s.r.uniform(-1, 1, 3), info["vb"]); s.L.append(s.prev[2]); return s.prev, None
def a(j):
    it, sc, l, sd, ns = j; cfg = T.copy.deepcopy(C); cfg["control"]["lam"]["value"] = l
    _, s = run_episode(cfg, 3, T.cycle_profile(it, cfg, T.R), T.FixedSupervisor(cfg), seed=sd, overrides={"load_scale": sc, "nosat": ns}, n_sub=5)
    return "a", j, {k: s[k] for k in ("max_dev_V", "rms_e_V", "outside_layer_n", "sat_frac")}
def b(j):
    sc, v0, sd = j; cfg = T.copy.deepcopy(C); ep = T.Episode(cfg, 3, T.cycle_profile("us06", cfg, T.R), sd, overrides={"load_scale": sc}, vsc0=v0); ep.log_every = 1; ep.log = np.full((ep.nchunk + 4, T.NLOG), np.nan)
    u = Rand(cfg, sd); u.reset(); o = ep.obs(); d = False; n = v = 0; rm = 1e9
    while not d:
        th, _ = u.decide(o, ep.info()); ep.ilog = 0; o, _, d, _ = ep.step(th); L = ep.log[:ep.ilog]; L = L[L[:, T.I["t"]] > .2]
        if len(L): D = np.abs(L[:, T.I["Dtrue"]] - L[:, T.I["Dhat"]]); k = L[:, T.I["ks"]]; n += len(L); v += int((D >= k).sum()); rm = min(rm, float((k / np.maximum(D, 1e-9)).min()))
    s = ep.summary(); return "b", j, {"n": n, "viol": v, "rmin": rm, "lam_min": min(u.L), "lam_max": max(u.L), **{k: s[k] for k in ("status", "max_dev_V", "outside_layer_n", "sat_frac", "vsc_min_V")}}
def g(x): return (a if x[0] == "a" else b)(x[1])
if __name__ == "__main__":
    J = [("b", (sc, v0, sd)) for sc, v0 in ((1., None), (1.1, None), (1.1, 215.)) for sd in (101, 102, 103)] + [("a", (i, sc, l, sd, ns)) for i, sc in T.TEST for l in (100., 250., 800.) for sd in (101, 102, 103) for ns in (0, 1)]
    with T.Pool(3) as p, open(T.R + "/data/processed/r1_doi_chung_chot.jsonl", "w") as f:
        for r in p.imap_unordered(g, J): f.write(json.dumps(r, default=float) + "\n"); f.flush()
