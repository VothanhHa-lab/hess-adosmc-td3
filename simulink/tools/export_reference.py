#!/usr/bin/env python3
"""Export reference data for the Simulink cross-check from the revision R1 Python kernel (phi0 = 0 gives the scaled-layer law of release V1.0).

Usage: export_reference.py <code_root> <out_dir> windows|cycles [n_proc] [window list, e.g. W1,S1]
  windows : 3 s windows of US06 (scale 1.0, noise seed 101) taken out of the full-cycle run, with the
            exact plant/controller state at the window start and the exact noise samples.
  cycles  : full-cycle summaries (CSV) for every test item, noise-free and seed 101.
"""
import copy, csv, os, sys
from multiprocessing import Pool
import numpy as np, numba
from scipy.io import savemat
ROOT, OUT, MODE = sys.argv[1:4]
NPROC = int(sys.argv[4]) if len(sys.argv) > 4 else 2
sys.path.insert(0, os.path.join(ROOT, "src")); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from hess.cycles import cycle_profile
from hess.env import Episode
from hess.kernel_sup import LOG_COLS, NLOG
from hess.params import IDX, load_config
from hess.supervisors import FixedSupervisor
CFG = load_config(os.path.join(ROOT, "configs", "nominal.yaml"))
NEW = {"phi0": 1.5, "lk": 4.0, "leth": 400.0, "lmax": 800.0}   # adaptive-lambda variant, outer_loop_study/results/lock.json (NEW); lam is lambda_0
PHI_FL = 3.0                               # fixed layer selected on NREL13, data/processed/r1_tradeoff.json (A-DO-SMC-FL|low)
CTRL = {1: 0, 2: 5, 3: 1, 4: 3, 5: 1, 7: 3, 8: 3, 9: 3, 10: 3}      # case number -> kernel controller (5 = DO-SMC sized over the whole lambda range)
KS_WIDE = 2600.0                           # data/processed/r1_tier1_baselines.json, ks_wide
if "lk" not in IDX:                        # laws 8 and 9 exist only in the kernel of outer_loop_study/src
    CTRL.pop(8); CTRL.pop(9)
NAME = {1: "PI", 2: "DOB-PI", 3: "DO-SMC", 4: "A-DO-SMC", 5: "DO-SMC 2600", 7: "A-DO-SMC 3 V layer", 8: "A-DO-SMC 1.5 V adaptive lam", 9: "A-DO-SMC 1.5 V filtered lam", 10: "A-DO-SMC 1.75 V layer"}
NOM = {c: l for c, l in {7: 250.0, 8: 100.0, 9: 100.0, 10: 150.0, 4: 250.0}.items() if c in CTRL}   # nominal observer gain per law
LAMS = (250.0, 100.0, 800.0)
# window: t0, t1, load scale, noise on, supervisor (kind, agent tag)
WIN = {"W1": (445.0, 448.0, 1.0, 1, ("fixed", None)), "W2": (298.0, 301.0, 1.0, 1, ("fixed", None)),
       "N1": (445.0, 448.0, 1.0, 0, ("fixed", None)),
       "S1": (328.5, 331.5, 1.1, 1, ("filterv2", "td3_filterv2_seed33")),
       "S2": (298.5, 301.5, 1.1, 1, ("mpcv", None))}
SEED = 101


@numba.njit
def noise_seq(seed, skip, n):
    np.random.seed(seed)
    for _ in range(skip):
        np.random.normal()
    o = np.empty(n)
    for i in range(n):
        o[i] = np.random.normal()
    return o


def make(c, lam, item="us06", scale=1.0, seed=SEED, ov=None):
    cfg = copy.deepcopy(CFG); cfg["control"]["lam"]["value"] = lam
    ep = Episode(cfg, CTRL[c], cycle_profile(item, cfg, ROOT), seed,
                 overrides={"load_scale": scale, "phi0": 0.0, **({"ks": KS_WIDE, "phi": KS_WIDE / 240.0} if c == 5 else {}), **({"phi0": PHI_FL} if c == 7 else {}), **(NEW if c in (8, 9) else {}), **({"ltau": 0.005} if c == 9 else {}), **({"phi0": 1.75} if c == 10 else {}), **(ov or {})}, n_sub=5)
    return ep, FixedSupervisor(cfg).theta


def write_params():
    p = make(4, 250.0)[0].p
    keys = [k for k in IDX if k not in ("switched", "ctrl", "delay", "kp_pi", "ki_pi", "phi0", "nosat", "as_eps", "as_gam", "as_kmax", "as_taus", "prec_ir", "uv_ir", "ci_dosmc", "lk", "leth", "lmax", "ltau", "obs2", "obs_z", "soc0", "vsc0", "alloc_mode")]
    with open(os.path.join(OUT, "..", "hess_params.m"), "w") as f:
        f.write("function P = hess_params()\n% GENERATED from configs/nominal.yaml by tools/export_reference.py. Do not edit by hand.\n")
        for k in keys:
            f.write(f"P.{k} = {float(p[IDX[k]])!r};\n")
        f.write(f"P.soc0 = {float(p[IDX['soc0']])!r};\nP.vsc0 = {float(p[IDX['vsc0']])!r};\nP.ctrl_id = 4;\nP.lk = 0.0;\nP.leth = 400.0;\nP.lmax = 800.0;\nP.phi0 = 0.0;\nP.ltau = 0.0;\nend\n")


def window(a):
    w, c, lam = a
    from evaluate import make_sup
    t0, t1, scale, noisy, (kind, tag) = WIN[w]
    ep, _ = make(c, lam, scale=scale, ov=None if noisy else {"sig_v": 0.0, "sig_i": 0.0})
    cfg = copy.deepcopy(CFG); cfg["control"]["lam"]["value"] = lam
    sup = make_sup(cfg, kind, tag)
    if w == "S1":                      # S1 replays the sag found with the agent of release V1.0, not the retrained seed 33
        z = np.load(os.path.join(ROOT, "simulink", "data", "td3_filterv2_seed33_v1.npz")); sup.actor.load([z[f"arr_{i}"] for i in range(len(z.files))])
    sup.reset()
    obs = ep.obs()
    while ep.k * ep.Ts < t0 - 1e-6:
        obs, *_ = ep.step(sup.decide(obs, ep.info())[0])
    x, m, p = ep.x.copy(), ep.mem.copy(), ep.p
    ic = dict(vdc=x[0], iLb=x[1], iLsc=x[2], vC=x[3], soc=x[4], xi=m[0], z=m[1], Pbf=m[2], ib_int=m[3],
              isc_int=m[4], Dprev=m[5], dDf=m[6], env=m[7], db=ep.pend[2], dsc=ep.pend[3], lam_prev=m[17] if c in (8, 9) else p[IDX["lam"]],
              e_prev=m[8], emax=0.0, sum_e2=0.0, n_sat=0.0, n_out=0.0, sum_ib2=0.0)
    n = int(round((t1 - t0) / ep.Ts)); tot0 = ep.tot.copy()
    ep.log = np.full((n + 2, NLOG), np.nan); ep.log_every = 1; ep.ilog = 0
    theta = []
    while ep.k * ep.Ts < t1 - 1e-6 and ep.status == 0:
        th = sup.decide(obs, ep.info())[0]; theta.append([ep.k * ep.Ts - t0, *th])
        obs, *_ = ep.step(th)
    d = ep.log_dict()
    assert len(d["t"]) == n and ep.status == 0
    s = slice(None, None, 20)
    savemat(os.path.join(OUT, f"ref_{w}_c{c}_lam{lam:g}.mat"), {
        "IC": {k: float(v) for k, v in ic.items()}, "t0": t0, "vdc": d["vdc"][:, None], "theta": np.array(theta),
        "Pset": {"ctrl_id": float({5: 3, 7: 4, 8: 4, 9: 4, 10: 4}.get(c, c)), "lam": lam, "ks": float(p[IDX["ks"]]), "phi": float(p[IDX["phi"]]),
                 "load_scale": scale, "sig_v": float(p[IDX["sig_v"]]), "sig_i": float(p[IDX["sig_i"]])},
        "names": np.array(list(LOG_COLS[1:]), dtype=object), "log1ms": np.column_stack([d[k][s] for k in LOG_COLS[1:]]),
        "n_sat": float((np.abs(d["u"] - d["u_un"]) > 1e-9).sum()), "n_out": float(ep.tot[15] - tot0[15]),
        "ctrl_name": NAME[c], "supervisor": f"{kind} {tag or ''}".strip(), "seed": float(SEED)},
        do_compression=True, oned_as="column")
    print(w, NAME[c], lam, "max|e| =", np.abs(d["vdc"] - 500).max(), "min vdc", d["vdc"].min(), "at", d["t"][d["vdc"].argmin()],
          "n_sat", int((np.abs(d["u"] - d["u_un"]) > 1e-9).sum()), flush=True)


def cycle(a):
    c, lam, item, sc, noisy = a
    ep, th = make(c, lam, item, sc, SEED, None if noisy else {"sig_v": 0.0, "sig_i": 0.0})
    while ep.dec < ep.ndec and ep.status == 0:
        ep.step(th)
    s = ep.summary()
    return [item, sc, NAME[c], c, f"{lam:g}", "seed101" if noisy else "none", s["status"], s["t_end_s"],
            repr(s["max_dev_V"]), repr(s["rms_e_V"]), repr(s["ib_rms_A"]), s["sat_frac"], int(s["outside_layer_n"]),
            repr(s["vsc_final_V"]), repr(s["soc_b_final"])]


if __name__ == "__main__":
    write_params()
    cs = [(c, l) for l in (250.0, 100.0) for c in (7, 1, 2, 3, 4)] + [(c, NOM[c]) for c in (8, 9, 10) if c in CTRL]
    with Pool(NPROC) as pool:
        if MODE == "windows":
            sel = sys.argv[5].split(",") if len(sys.argv) > 5 else list(WIN)
            jobs = [(w, c, l) for w in sel for c, l in NOM.items() if w[0] == "S" or c == 10] + \
                   [(w, c, l) for w in sel if w[0] != "S" for l in LAMS for c in CTRL]
            jobs = [j for j in jobs if not os.path.exists(os.path.join(OUT, f"ref_{j[0]}_c{j[1]}_lam{j[2]:g}.mat"))]
            pool.map(window, jobs, chunksize=1)
            pr = cycle_profile("us06", CFG, ROOT); Ts = CFG["timing"]["Ts"]["value"]
            for w in sel:
                t0, t1 = WIN[w][:2]
                n = int(round((t1 - t0) / Ts)) + 1; k0 = int(round(t0 / Ts))
                i0, i1 = int(round(t0 / pr["dt"])), int(round(t1 / pr["dt"])) + 1
                savemat(os.path.join(OUT, f"window_{w}.mat"), {
                    "t0": t0, "T": t1 - t0, "seed": float(SEED),
                    "noise": noise_seq(SEED, 5 * k0, 5 * n).reshape(n, 5) if WIN[w][3] else np.zeros((n, 5)),
                    "t_load": (np.arange(i1 - i0 + 1) * pr["dt"])[:, None], "P_load": pr["P"][i0:i1 + 1][:, None]},
                    do_compression=True)
        else:
            for it in ("us06", "wltc_high_3b", "wltc_extrahigh_3"):
                pr = cycle_profile(it, CFG, ROOT)
                savemat(os.path.join(OUT, f"cycle_{it}.mat"), {"dt": pr["dt"], "P_load": pr["P"][:, None],
                        "T": np.floor(pr["Tend"] / 0.1 + 1e-9) * 0.1}, do_compression=True)
            jobs = [(c, l, it, float(sc), nz) for it, sc in CFG["agent"]["test_set"] for nz in (0, 1) for c, l in cs]
            path = os.path.join(OUT, "python_cycle_reference.csv")      # resumable: finished rows are kept
            hdr = "cycle,scale,controller,ctrl_id,lambda,noise,status,t_end_s,max_dev_V,rms_e_V,ib_rms_A,sat_frac,outside_layer_n,vsc_final_V,soc_b_final".split(",")
            old = [r for r in csv.reader(open(path))][1:] if os.path.exists(path) else []
            old = [r for r in old if len(r) == len(hdr)]
            done = {(int(r[3]), float(r[4]), r[0], float(r[1]), int(r[5] == "seed101")) for r in old}
            with open(path, "w", newline="") as f:
                w = csv.writer(f); w.writerow(hdr); w.writerows(old); f.flush()
                for r in pool.imap(cycle, [j for j in jobs if j not in done]):
                    w.writerow(r); f.flush()
