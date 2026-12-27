#!/usr/bin/env python3
"""Evaluation of the locked design on three cycles never used before: EPA LA92, SC03, NYCC (standard speed traces, FTP load model of configs/nominal.yaml).

    danh_gia.py thu            regression on US06 (already published), before the lock; never touches the new cycles
    danh_gia.py khoa           writes KHOA.json (time, protocol, sha256) and refuses to overwrite it
    danh_gia.py t1|t2|gt|d     runs one part; every hash is checked first; results are appended, finished runs are never repeated
Parts: t1 outer loops of Table 5 (fixed supervisor); t2 supervisors with the proposed law; gt Assumption 1 and Proposition A1 at every 50 us sample;
d supplementary traction-power limit (scheme D), only for the t2 runs that had a power deficit.
"""
import copy, glob, hashlib, json, os, sys, time
from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); R1 = os.path.dirname(H); CH, TN = os.path.join(R1, "code_chot"), os.path.join(R1, "thu_nghiem_bo_quan_sat")
PART = sys.argv[1] if len(sys.argv) > 1 else ""; SUB = sys.argv[2] if len(sys.argv) > 2 else ""      # thu <part>
P_ = SUB if PART == "thu" else PART
SRC = {"t1": os.path.join(TN, "src"), "d": os.path.join(H, "src_D")}.get(P_, os.path.join(CH, "src"))
sys.path[:0] = [SRC, os.path.join(CH, "scripts")]; os.environ["HESS_SRC"] = SRC
AG = (11, 22, 33, 44, 55, 66, 77, 88, 99, 110); SD = (101, 102, 103)
CYC = ("la92", "sc03", "nycc"); SCALE = (1.0, 1.2)
T1 = ("FL-NDO1", "SUBMITTED", "DOB-PI", "DOB-PI+NDO2", "DO-SMC", "DO-ASMC", "MPC", "NEW")
SUPS = [("fixed", 0, 0), ("rule", 0, 0), ("mpcp", 0, 0), ("mpcv", 0, 0)] + [("nofilter", a, 0) for a in AG[:3]] + [("filterv2", a, r) for r in (0, 1) for a in AG]
KEYS = ("status", "sat_frac", "max_dev_V", "rms_e_V", "rms_du_A", "vdc_min_V", "vsc_min_V", "vsc_final_V", "soc_b_final", "ib_rms_A", "ib_peak_A", "t_e5_s", "t_end_s", "outside_layer_n")
PROTOCOL = {
 "cycles": CYC, "load_scales": {"primary": 1.0, "stress (secondary)": 1.2}, "noise_seeds": SD, "noise_free": "seed 0 = same run without measurement noise (t1, gt)",
 "failure_levels": {"1": "max|e| > 5 V, no saturated sample", "2": "at least one saturated sample, run finished", "3": "run stopped by the simulator"}, "failed": "level 2 or 3",
 "primary_endpoints": [
  "P1 (tier 1): max|e| averaged over seeds 101-103, proposed law vs DOB-PI and vs DOB-PI with second-order observer, per cycle, load x1.0, reported with RMS du",
  "P2 (tier 2): number of failed runs of the ten TD3 + filter agents without and with the safety switch, per cycle and load; the agent is the statistical unit",
  "P3 (tier 2): battery RMS current of the ten TD3 + filter agents (mean over seeds, then over agents, 95 % bootstrap CI over agents) vs fixed parameters, SOC rule and MPC-EMS persistence, per cycle, load x1.0"],
 "secondary_endpoints": ["load x1.2 for all of the above", "other outer loops of Table 5", "TD3 without filter, MPC-EMS preview", "Assumption 1: violating samples and smallest ratio", "Proposition A1: bound vs measured |e|", "terminal SC voltage"],
 "rules": ["no design, parameter, agent or metric is changed after the first run", "each run is executed once; all runs are reported, including unfavourable ones", "scheme D is a supplementary test decided by the author on 2026-12-24 and is not part of the design; it is run only on t2 runs with sat_frac > 0"],
 "known_before_lock": "Speed traces were downloaded and checked for length and distance only. No simulation of these cycles was run before the lock."}


def files():
    F = [os.path.join(H, "danh_gia.py")] + glob.glob(H + "/data/cycles/*.csv") + glob.glob(H + "/src_D/hess/*.py") + glob.glob(CH + "/src/hess/*.py") + glob.glob(TN + "/src/hess/*.py")
    F += [CH + "/configs/nominal.yaml", TN + "/configs/nominal.yaml", TN + "/ket_qua/lock.json"] + [CH + "/scripts/" + x for x in ("evaluate.py", "r1_rta.py", "r1_tang1_chot.py", "r1_bien_nhieu.py")]
    F += glob.glob(CH + "/data/agents/td3_filterv2_seed*_best.npz") + glob.glob(CH + "/data/agents/td3_nofilter_seed*_best.npz") + [CH + "/data/processed/" + x for x in ("mpc_ems_selection.json", "validation_baselines.json", "r1_rta_design.json", "r1_design_lock.json")]
    return {os.path.relpath(f, R1): hashlib.sha256(open(f, "rb").read()).hexdigest() for f in sorted(F)}


def root(c): return CH if c == "us06" else H
def noise(s): return {} if s else {"sig_v": 0.0, "sig_i": 0.0}


def one(j):
    import numpy as np, yaml
    from hess.cycles import cycle_profile
    from hess.env import Episode, run_episode
    from hess.supervisors import FixedSupervisor
    kind, tag, rta, c, sc, sd = j
    if P_ == "t1":
        cfg = yaml.safe_load(open(TN + "/configs/nominal.yaml")); ctrl, ov, lam = json.load(open(TN + "/ket_qua/lock.json"))[kind]
        cfg["control"]["lam"]["value"] = lam
        try:
            _, s = run_episode(cfg, ctrl, cycle_profile(c, cfg, root(c)), FixedSupervisor(cfg), seed=sd or 101, overrides={"load_scale": sc, **ov, **noise(sd)}, n_sub=5)
        except np.linalg.LinAlgError as ex:
            return j, {"status": f"FAILED({ex})"}
        return j, {k: s[k] for k in KEYS if k in s}
    from evaluate import make_sup
    from r1_rta import CFG, RTASupervisor
    cfg = copy.deepcopy(CFG); sup = make_sup(cfg, kind, f"td3_{kind}_seed{tag}"); pr = cycle_profile(c, cfg, root(c))
    if P_ in ("t2", "d"):
        if rta: sup = RTASupervisor(cfg, sup, json.load(open(CH + "/data/processed/r1_rta_design.json"))["selected_margin"])
        ep, s = run_episode(cfg, 3, pr, sup, seed=sd or 101, overrides={"load_scale": sc, **noise(sd), **({"lim_d": 1.0} if P_ == "d" else {})}, n_sub=5)
        r = {k: s[k] for k in KEYS if k in s}
        if rta: r.update(rta_on_frac=sup.n_on / max(sup.n, 1), rta_switches=int(sup.n_switch))
        if P_ == "d": r.update(Ecut_kJ=ep.blk[9] / 1e3, Pcut_kW=ep.blk[10] / 1e3, tcut_s=ep.blk[11], n_viol=int(ep.blk[5]), min_ratio=ep.blk[6])
        return j, r
    import r1_bien_nhieu as B                                                   # part gt
    from hess.params import IDX
    T = B.T; I = T.I; ep = Episode(cfg, 3, pr, sd or 101, overrides={"load_scale": sc, **noise(sd)}); ep.log_every = 1; ep.log = np.full((ep.nchunk + 4, T.NLOG), np.nan); p = ep.p
    phi = p[IDX["phi0"]]; st = np.zeros(17); st[13] = st[16] = -1e9; sup.reset(); o = ep.obs(); d = False; v = 0; rm = 1e9
    while not d:
        th, _ = sup.decide(o, ep.info()); ep.ilog = 0; o, _, d, _ = ep.step(th); L = ep.log[:ep.ilog]
        B.scan(np.append(L[:, I["vdc"]], ep.x[0]), *[L[:, I[k]].copy() for k in ("u", "u_un", "Dhat", "ks", "s")], st, 1 / p[IDX["Cdc_nom"]], ep.Ts, p[IDX["cv"]], phi)
        D = np.abs(L[:, I["Dtrue"]] - L[:, I["Dhat"]]); m = L[:, I["t"]] > .2; v += int((D[m] >= L[m, I["ks"]]).sum())
        if m.any(): rm = min(rm, float((L[m, I["ks"]] / np.maximum(D[m], 1e-9)).min()))
    return j, dict(phi0=phi, n_max=st[3], Omega=st[14], s_max=st[4], x_max=st[5], e_max=st[6], sat=st[12], cond_step=st[7], cond_a=st[8], viol29=v, rmin29=rm, n=st[10], bound_e=2 * phi + st[3] + st[14], max_dev_V=ep.summary()["max_dev_V"])


def jobs(cyc, scales):
    if P_ == "t1": return [(n, 0, 0, c, s, d) for c in cyc for s in scales for n in T1 for d in SD + (0,)]
    if P_ == "t2": return [(*u, c, s, d) for c in cyc for s in scales for u in SUPS for d in SD]
    if P_ == "gt": return [(k, a, 0, c, s, d) for c in cyc for s in scales for k, a in [("fixed", 0)] + [("filterv2", a) for a in AG] for d in SD + (0,)]
    return [tuple(x["j"]) for x in map(json.loads, open(H + "/ket_qua/t2.jsonl")) if x["r"]["sat_frac"] > 0]


def run(J, out):
    done = {tuple(json.loads(l)["j"]) for l in open(out)} if os.path.exists(out) else set(); todo = [j for j in J if j not in done]
    print(P_, len(J), "runs,", len(todo), "to do", flush=True); t0 = time.time()
    with Pool(int(os.environ.get("R1_PROCS", 5))) as p, open(out, "a") as f:
        for i, (j, r) in enumerate(p.imap_unordered(one, todo)):
            f.write(json.dumps({"j": j, "r": r}, default=float) + "\n"); f.flush()
            if i % 40 == 0: print(P_, i + 1, "/", len(todo), f"{time.time() - t0:.0f} s", flush=True)
    print(P_, "xong", f"{time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    os.makedirs(H + "/ket_qua", exist_ok=True); K = H + "/KHOA.json"
    if PART == "khoa":
        assert not os.path.exists(K), "da khoa"
        json.dump({"locked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "protocol": PROTOCOL, "sha256": files()}, open(K, "w"), indent=1, ensure_ascii=False); print("khoa", len(files()), "tep")
    elif PART == "thu":
        J = {"t1": [(n, 0, 0, "us06", 1.0, 101) for n in T1], "t2": [(*u, "us06", 1.1, 101) for u in (("fixed", 0, 0), ("rule", 0, 0), ("mpcp", 0, 0), ("mpcv", 0, 0), ("nofilter", 11, 0), ("filterv2", 110, 0), ("filterv2", 110, 1), ("filterv2", 88, 0))],
             "gt": [("filterv2", 88, 0, "us06", 1.1, 101), ("fixed", 0, 0, "us06", 1.0, 101)], "d": [("filterv2", 110, 0, "us06", 1.1, 101), ("mpcv", 0, 0, "us06", 1.1, 101)]}[SUB]
        run(J, H + f"/ket_qua/thu_us06_{SUB}.jsonl")
    else:
        assert json.load(open(K))["sha256"] == files(), "thiet ke da doi sau khi khoa"
        run(jobs(CYC, SCALE), H + f"/ket_qua/{PART}.jsonl")
