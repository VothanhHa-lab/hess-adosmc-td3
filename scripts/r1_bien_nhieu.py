"""Practical bound with measurement noise (Proposition 2, appendix A.7): per-sample check of the sampled closed loop.
s~_k = e_k + cv*xi_k (true e), d_k = (e_{k+1}-e_k)/Ts - g u_k, D~_k = d_k - Dhat_k, R+-_{k+1} = max(0, R+-_k + Ts(+-D~_k - ks_k)).
Claim: |s~_k| <= phi0 + nmax + max R, |cv xi_k| <= phi0, |e_k| <= 2 phi0 + nmax + max R, for an unsaturated command."""
import json, sys
import r1_tang1_chot as T
from numba import njit
np = T.np
@njit
def scan(vdc, u, uun, Dh, ks, s, st, g, Ts, cv, phi):
    x, Rp, Rm = st[0], st[1], st[2]
    for k in range(len(u)):
        e = vdc[k] - 500.; n = s[k] - x - e; sg = e + x; y = s[k] - x
        st[3] = max(st[3], abs(n)); st[4] = max(st[4], abs(sg)); st[5] = max(st[5], abs(x)); st[6] = max(st[6], abs(e))
        Dt = (vdc[k + 1] - vdc[k]) / Ts - g * u[k] - Dh[k]
        st[7] = max(st[7], Ts * (abs(Dt) + ks[k] + cv * abs(y)) / (2 * phi)); st[8] = max(st[8], Ts * ks[k] / phi)
        st[9] += abs(Dt) >= ks[k]; st[10] += 1; st[11] += n * n; st[12] += u[k] != uun[k]
        st[13] = max(st[13], abs(sg) - phi - abs(n) - max(Rp, Rm))      # margin with the sample's own noise (diagnostic only)
        st[16] = max(st[16], abs(Dt) - ks[k])
        Rp = max(0., Rp + Ts * (Dt - ks[k])); Rm = max(0., Rm + Ts * (-Dt - ks[k]))
        st[14] = max(st[14], Rp, Rm)
        if abs(s[k]) <= phi: x += cv * Ts * y
    st[0], st[1], st[2] = x, Rp, Rm
def f(j):
    it, sc, lam, sd, nz = j; cfg = T.copy.deepcopy(T.C); cfg["control"]["lam"]["value"] = lam
    ep = T.Episode(cfg, 3, T.cycle_profile(it, cfg, T.R), sd, overrides={"load_scale": sc, **({} if nz else {"sig_v": 0., "sig_i": 0.})})
    ep.log_every = 1; ep.log = np.full((ep.nchunk + 4, T.NLOG), np.nan); I = T.I; p = ep.p; from hess.params import IDX
    g = 1 / p[IDX["Cdc_nom"]]; Ts = ep.Ts; cv = p[IDX["cv"]]; phi = p[IDX["phi0"]]; st = np.zeros(17); st[13] = st[16] = -1e9
    sup = T.FixedSupervisor(cfg); sup.reset(); o = ep.obs(); d = False
    while not d:
        th, _ = sup.decide(o, ep.info()); ep.ilog = 0; o, _, d, _ = ep.step(th); L = ep.log[:ep.ilog]
        scan(np.append(L[:, I["vdc"]], ep.x[0]), L[:, I["u"]].copy(), L[:, I["u_un"]].copy(), L[:, I["Dhat"]].copy(), L[:, I["ks"]].copy(), L[:, I["s"]].copy(), st, g, Ts, cv, phi)
    s = ep.summary(); O = st[14]
    return dict(item=it, scale=sc, lam=lam, seed=sd, noise=nz, phi0=phi, n_max=st[3], sigma_n=float(np.sqrt(st[11] / st[10])), Omega=O, s_max=st[4], x_max=st[5], e_max=st[6], max_dev_V=s["max_dev_V"], sat=st[12], cond_step=st[7], cond_a=st[8], viol=st[9], n=st[10], depth=st[16], bound_e=2 * phi + st[3] + O, sharp=st[13])
if __name__ == "__main__":
    J = [("us06", 1., 150., 101, True)] if sys.argv[1] == "thu" else [(i, sc, l, sd, nz) for l in (150., 100., 250., 800.) for i, sc in T.TEST for sd, nz in T.N]
    with T.Pool(5) as p, open(T.R + f"/data/processed/r1_bien_nhieu_{sys.argv[1]}.jsonl", "w") as o:
        for r in p.imap_unordered(f, J, chunksize=1): o.write(json.dumps(r, default=float) + "\n"); o.flush(); print(r if len(J) == 1 else ".", flush=True)
