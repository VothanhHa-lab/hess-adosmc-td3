"""Where the reaching condition |D~| < ks fails on US06 (proposed law, lam = 150): time, run length, true load power, elapsed time since the last large load step."""
import json, sys
import r1_tang1_chot as T
np = T.np
def f(sd):
    ep = T.Episode(T.copy.deepcopy(CF), 3, T.cycle_profile("us06", CF, T.R), sd, overrides={"load_scale": 1.0}); ep.log_every = 1; ep.log = np.full((ep.nchunk + 4, T.NLOG), np.nan)
    s = T.FixedSupervisor(CF); s.reset(); o = ep.obs(); d = False; out = []
    while not d:
        th, _ = s.decide(o, ep.info()); ep.ilog = 0; o, _, d, _ = ep.step(th); L = ep.log[:ep.ilog]
        D = np.abs(L[:, T.I["Dtrue"]] - L[:, T.I["Dhat"]]); k = L[:, T.I["ks"]]
        for i in np.flatnonzero((D >= k) & (L[:, T.I["t"]] > .2)): out.append((float(L[i, T.I["t"]]), float(D[i]), float(k[i])))
    return sd, out
CF = T.copy.deepcopy(T.C); CF["control"]["lam"]["value"] = 150.
if __name__ == "__main__":
    R = {}
    with T.Pool(3) as p:
        for sd, o in p.imap(f, (101, 102, 103)):
            R[sd] = o; print(sd, len(o)); [print("  t=%.5f s  fractional part %.2f ms  |D~|=%.0f ks=%.0f" % (t, 1e3 * (t - np.floor(t)), a, b)) for t, a, b in o]
    json.dump(R, open(T.R + "/data/processed/r1_vi_tri_vi_pham.json", "w"))
