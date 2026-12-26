#!/usr/bin/env python3
"""Tier 2 data for HESS_R1_T2, exported from the revision R1 Python code.

Usage: export_tier2.py <code_root of the final law> <out_dir> [--refresh-td3]   (agents 1-9 = previous agents, copied from the existing tier2.mat)
  tier2.mat                    constants + trained TD3 actor weights
  python_tier2_reference.csv   full-cycle summaries (tier-1 law c as in law_params.m; noise-free, US06 x1.0 and x1.1); finished rows are kept
"""
import sys, os
ROOT, OUT = sys.argv[1:3]; FLAGS = sys.argv[3:]; sys.argv = sys.argv[:1] + [ROOT, OUT, "none"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import copy, csv
from multiprocessing import Pool
import numpy as np
from scipy.io import savemat
import export_reference as X
from evaluate import make_sup
from hess.params import IDX
c = X.CFG; A = c["agent"]; R = A["reward"]; g = lambda s, k: float(c[s][k]["value"])
C = {k: g("plant", k) for k in ("ocv_nom", "ocv_slope", "soc_ref", "R0b", "Csc")}
C |= {k: g("limits", k) for k in ("vscmin", "vscmax", "Ibmax", "Iscmax")} | {k: g("vehicle", k) for k in ("P_trac_max", "P_regen_max")}
C |= {k: g("supervision", k) for k in ("kE", "Prec_max")}
C |= {"theta0": [g("control", "taub"), g("supervision", "vsc_ref"), g("control", "lam")], "rule_tau": A["rule_tau_range"], "d_norm": R["dhat_norm"],
      "tau_range": A["tau_range"], "vsc_range": A["vsc_range"], "lam_range": A["lam_range"], "u_tau_range": A["unfiltered_tau_range"],
      "u_vsc_range": A["unfiltered_vsc_range"], "u_lam_range": A["unfiltered_lam_range"], "rate_log_tau": A["rate_log_tau"], "rate_vsc": A["rate_vsc"],
      "rate_lam": A["rate_lam"], "reserve_s": A["reserve_s"], "E_res": A["reserve_energy_J"], "deficit_ref": A["mpc_ems"].get("deficit_ref_W", 1000.0),
      "pen_lo": R["sc_pen_lo"], "pen_hi": R["sc_pen_hi"], "pen_lo_s": R["sc_pen_lo_scale"], "pen_hi_s": R["sc_pen_hi_scale"],
      **{k: R[k] for k in ("w_rms", "w_slew", "w_sat", "w_soc", "slew_ref")}}
C = {k: np.array(v, float) for k, v in C.items()}
assert A["mpc_ems"]["n_grid"] == 5 and set(A["mpc_ems"]["horizon_s"].values()) == {2.0}
from scipy.io import loadmat
def actor(n):
    z = np.load(f"{ROOT}/data/agents/{n}_best.npz"); return {k: z[f"arr_{j}"] for j, k in enumerate(("W1", "W2", "W3", "b1", "b2", "b3"))}
SEEDS = tuple(range(11, 111, 11))
new = [f"td3_filterv2_seed{s}" for s in SEEDS] + [f"td3_{f}_seed{s}" for f in ("nofilter", "filter") for s in (11, 22, 33)]
old = loadmat(f"{OUT}/tier2.mat", squeeze_me=False)["C"][0, 0]["agent"]            # agents trained under the submitted law (c = 4)
ag = np.empty((1, 25), object)
for i in range(9):
    ag[0, i] = {k: old[0, i][k][0, 0] for k in ("W1", "W2", "W3", "b1", "b2", "b3")}
for i, n in enumerate(new):
    ag[0, 9 + i] = actor(n)
C["agent"] = ag; C["agent_names"] = np.array([f"submitted law, {f} seed {s}" for f in ("filter v2", "no filter", "filter v1") for s in (11, 22, 33)] + [f"final law, {n}" for n in new], object)
SUP = {"fixed": ("fixed", None), "rule": ("rule", None), "mpcp": ("mpcp", None), "mpcv": ("mpcv", None)}
SUP |= {f"td3_{s}": ("filterv2", f"td3_filterv2_seed{s}") for s in SEEDS} | {f"td3nf_{s}": ("nofilter", f"td3_nofilter_seed{s}") for s in (11, 22, 33)} | {f"td3v1_{s}": ("filter", f"td3_filter_seed{s}") for s in (11, 22, 33)}


def cycle(a):
    name, sc, c1 = a; kind, tag = SUP[name]; lam = X.NOM[c1]
    cfg = copy.deepcopy(X.CFG); cfg["control"]["lam"]["value"] = lam
    ep, _ = X.make(c1, lam, scale=sc, ov={"sig_v": 0.0, "sig_i": 0.0}); sup = make_sup(cfg, kind, tag); sup.reset(); obs = ep.obs()
    while ep.dec < ep.ndec and ep.status == 0:
        obs, *_ = ep.step(sup.decide(obs, ep.info())[0])
    s = ep.summary()
    return ["us06", sc, name, s["status"], s["t_end_s"], repr(s["max_dev_V"]), repr(s["rms_e_V"]), repr(s["ib_rms_A"]), s["sat_frac"], int(s["outside_layer_n"]), repr(s["vsc_min_V"]), repr(s["vsc_final_V"]), f"{c1:d}"]


if __name__ == "__main__":
    savemat(f"{OUT}/tier2.mat", {"C": C}, do_compression=True)
    path = f"{OUT}/python_tier2_reference.csv"
    hdr = "cycle,scale,supervisor,status,t_end_s,max_dev_V,rms_e_V,ib_rms_A,sat_frac,outside_layer_n,vsc_min_V,vsc_final_V,c".split(",")
    old = [r for r in csv.reader(open(path))][1:] if os.path.exists(path) else []
    old = [r for r in old if not (r[-1] == "10" and r[2].startswith("td3") and "--refresh-td3" in FLAGS)]; done = {(r[2], float(r[1]), int(r[-1])) for r in old}
    with open(path, "w", newline="") as f, Pool(2) as pool:
        w = csv.writer(f); w.writerow(hdr); w.writerows(old); f.flush()
        jobs = [(n, sc, 10) for sc in (1.1, 1.0) for n in SUP]
        for r in pool.imap(cycle, [j for j in jobs if j not in done]):
            w.writerow(r); f.flush(); print(r, flush=True)
