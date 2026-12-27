"""Proposition A1 check with the learned supervisors (TD3 + filter, no RTA): US06 x1.0 and x1.1, noise-free and noise seed 101."""
import json
import r1_bien_nhieu as B
from evaluate import make_sup
from hess.params import IDX
T, np = B.T, B.np
def f(j):
    ag, sc, nz = j; cfg = T.copy.deepcopy(T.C); ep = T.Episode(cfg, 3, T.cycle_profile("us06", cfg, T.R), 101, overrides={"load_scale": sc, **({} if nz else {"sig_v": 0., "sig_i": 0.})})
    ep.log_every = 1; ep.log = np.full((ep.nchunk + 4, T.NLOG), np.nan); I = T.I; p = ep.p
    g = 1 / p[IDX["Cdc_nom"]]; cv = p[IDX["cv"]]; phi = p[IDX["phi0"]]; st = np.zeros(17); st[13] = st[16] = -1e9
    sup = make_sup(cfg, "filterv2", f"td3_filterv2_seed{ag}"); sup.reset(); o = ep.obs(); d = False; v = 0; rm = 1e9
    while not d:
        th, _ = sup.decide(o, ep.info()); ep.ilog = 0; o, _, d, _ = ep.step(th); L = ep.log[:ep.ilog]
        B.scan(np.append(L[:, I["vdc"]], ep.x[0]), *[L[:, I[k]].copy() for k in ("u", "u_un", "Dhat", "ks", "s")], st, g, ep.Ts, cv, phi)
        D = np.abs(L[:, I["Dtrue"]] - L[:, I["Dhat"]]); m = L[:, I["t"]] > .2; v += int((D[m] >= L[m, I["ks"]]).sum())
        if m.any(): rm = min(rm, float((L[m, I["ks"]] / np.maximum(D[m], 1e-9)).min()))
    return dict(agent=ag, scale=sc, noise=nz, phi0=phi, n_max=st[3], Omega=st[14], s_max=st[4], x_max=st[5], e_max=st[6], sat=st[12], cond_step=st[7], cond_a=st[8], viol=st[9], viol29=v, rmin29=rm, n=st[10], bound_e=2 * phi + st[3] + st[14])
if __name__ == "__main__":
    J = [(a, sc, nz) for sc in (1.0, 1.1) for a in (11, 22, 33, 44, 55, 66, 77, 88, 99, 110) for nz in (False, True)]
    with T.Pool(5) as p, open(T.R + "/data/processed/r1_bien_nhieu_td3.jsonl", "w") as o:
        for r in p.imap_unordered(f, J, chunksize=1): o.write(json.dumps(r, default=float) + "\n"); o.flush()
