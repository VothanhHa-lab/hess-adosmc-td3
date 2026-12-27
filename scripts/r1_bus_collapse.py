#!/usr/bin/env python3
"""Revision R1: anatomy of the bus-voltage excursions counted as "not failed".

(1) Every configuration of the paper with a deep excursion (US06 x1.0/x1.1): duration, minimum v_dc, battery current.
(2) Sample-by-sample log (50 us) around the event of filtered agent seed 33 on US06 x1.1 (noise seed 101).
(3) Energy check: C v dv/dt = P_inj - P_L integrated over the fall, and the closed-form fall time for constant deficit.
(4) Diagnostic run: same agent, SC cut-off tested on the IR-compensated voltage (uv_ir = 1) -- isolates the cause.
Output: data/processed/r1_bus_collapse.json, data/processed/r1_bus_collapse_seed33.npz (fine log)
"""
import sys
from multiprocessing import Pool
from r1_common import *  # noqa: F401,F403
from r1_common import CFG, PROC, ROOT, cycle_profile, json, np, os
from evaluate import make_sup
from hess.env import Episode
from hess.kernel_sup import NLOG

C = CFG["plant"]["Cdc"]["value"]; R = CFG["plant"]["Resr"]["value"]; VMIN = CFG["limits"]["vscmin"]["value"]
IB = CFG["limits"]["Ibmax"]["value"]; VREF = 500.0
CSC, RSC, RB, LSC, LB = (CFG["plant"][k]["value"] for k in ("Csc", "rsc", "rb", "Lsc", "Lb"))


def events(d):
    """Contiguous excursions |e| > 5 V (gaps < 20 ms merged) from a 1 ms log."""
    i = np.nonzero(np.abs(d["vdc"] - VREF) > 5.0)[0]
    if not len(i):
        return []
    out = []
    for q in np.split(i, np.nonzero(np.diff(d["t"][i]) > 0.02)[0] + 1):
        a, b = q[0], q[-1]
        out.append({"t0_s": d["t"][a], "t1_s": d["t"][b], "dur_s": d["t"][b] - d["t"][a], "vdc_min_V": d["vdc"][a:b + 1].min(),
                    "ib_max_A": d["iLb"][a:b + 1].max(), "vC_start_V": d["vC_sc"][a], "PL_max_kW": d["P_L"][a:b + 1].max() / 1e3})
    return out


def coarse(a):
    label, kind, tag, scale, seed, ov = a
    ep = Episode(CFG, 3, cycle_profile("us06", CFG, ROOT), seed, overrides={"load_scale": scale, **ov}, log_every=20, n_sub=5)
    sup = make_sup(CFG, kind, tag); sup.reset(); o = ep.obs(); done = False
    while not done:
        th, _ = sup.decide(o, ep.info()); o, _, done, _ = ep.step(th)
    s = ep.summary(); d = ep.log_dict(); s["events"] = events(d)
    s["abs_e_end_V"] = float(np.abs(d["vdc"][-1000:] - VREF).max())      # last 1 s of the cycle
    s["ib_over_1C_s"] = float(np.mean(d["iLb"] > 1.01 * IB) * ep.k * ep.Ts)
    return label, scale, seed, s


def fine(t0=326.9, t1=330.5):
    ep = Episode(CFG, 3, cycle_profile("us06", CFG, ROOT), 101, overrides={"load_scale": 1.1}, log_every=20, n_sub=5)
    ep.log = np.full((int((t1 - t0) * 2e4) + 4000, NLOG), np.nan); ep.log_every = 0
    sup = make_sup(CFG, "filterv2", "td3_filterv2_seed33"); sup.reset(); o = ep.obs()
    while ep.k * ep.Ts < t1 - 1e-9:
        ep.log_every = 1 if ep.k * ep.Ts >= t0 - 1e-9 else 0
        th, _ = sup.decide(o, ep.info()); o, _, _, _ = ep.step(th)
    return ep.log_dict()


def main():
    jobs = [("TD3 + filter v2, agent 33", "filterv2", "td3_filterv2_seed33", 1.1, s, {}) for s in (101, 102, 103)]
    jobs += [("MPC-EMS, load preview", "mpcv", None, 1.1, s, {}) for s in (101, 102, 103)]
    jobs += [(f"TD3 without filter, agent {g}", "nofilter", f"td3_nofilter_seed{g}", sc, 101, {}) for g in (11, 22, 33) for sc in (1.0, 1.1)]
    jobs += [("Diagnostic: agent 33, cut-off tested on v_C", "filterv2", "td3_filterv2_seed33", 1.1, 101, {"uv_ir": 1})]
    f_out = os.path.join(PROC, "r1_bus_collapse.json")
    if "--post" in sys.argv:                  # recompute the event analysis only, keep the stored cycle runs
        out = {"runs": json.load(open(f_out))["runs"]}
    else:
        with Pool(2) as pool:
            res = pool.map(coarse, jobs, chunksize=1)
        out = {"runs": [{"label": l, "scale": sc, "seed": sd, **s} for l, sc, sd, s in res]}
    d = fine()
    d["i_inj"] = C * d["Dtrue"] + d["u"] + d["P_L"] / d["vdc"]
    d["v_sc_t"] = d["vC_sc"] - R * d["iLsc"]
    np.savez_compressed(os.path.join(PROC, "r1_bus_collapse_seed33.npz"), **{k: v.astype(np.float64 if k == "t" else np.float32) for k, v in d.items()})
    t, v = d["t"], d["vdc"]; Ts = 5e-5
    ev = []
    for lo, hi in ((327.0, 328.5), (329.0, 330.4)):
        w = (t >= lo) & (t < hi)
        idx = np.nonzero(w)[0]; vv = v[idx]
        a = idx[np.nonzero(np.abs(vv - VREF) > 5)[0][0]]; b = idx[np.nonzero(np.abs(vv - VREF) > 5)[0][-1]]
        a0 = idx[np.nonzero(np.abs(vv - VREF) > 1)[0][0]]
        f = a0 + np.nonzero(v[a0:b] < d["vb_t"][a0:b])[0][0]       # bus reaches the battery terminal voltage
        E = 0.5 * C * (v[a0] ** 2 - v[f] ** 2); s = slice(a0, f); x = lambda k: d[k][s].astype(float)
        # energy ledger from slowly varying signals (the SC current is chopped sample by sample, so a point-sampled
        # bus current would alias): SC energy from the change of v_C, battery power from v_b i_b, ohmic losses from i^2
        Esc = 0.5 * CSC * (d["vC_sc"][a0] ** 2 - d["vC_sc"][f] ** 2)
        Eloss = float(np.sum((R + RSC) * x("iLsc") ** 2 + RB * x("iLb") ** 2) * Ts)
        dEl = 0.5 * LSC * (d["iLsc"][f] ** 2 - d["iLsc"][a0] ** 2) + 0.5 * LB * (d["iLb"][f] ** 2 - d["iLb"][a0] ** 2)
        Eb, EL = float(np.sum(x("vb_t") * x("iLb")) * Ts), float(np.sum(x("P_L")) * Ts)
        Ei = EL - (Eb + Esc - Eloss - dEl); mean = Ei / ((f - a0) * Ts)
        ev.append({"t_leave_1V_s": t[a0], "t_e5_first_s": t[a], "t_e5_last_s": t[b], "dur_e5_s": t[b] - t[a],
                   "t_e50_s": float(np.sum(np.abs(v[idx] - VREF) > 50) * Ts), "vdc_min_V": v[idx].min(),
                   "fall_time_s": t[f] - t[a0], "v_fall_end_V": v[f], "E_cap_J": E, "E_deficit_ledger_J": Ei, "E_load_J": EL, "E_batt_J": Eb, "E_sc_J": float(Esc), "E_loss_J": Eloss, "dP_mean_W": mean,
                   "t_closed_form_s": E / mean, "vC_start_V": d["vC_sc"][a0], "vsc_t_start_V": d["v_sc_t"][a0],
                   "isc_start_A": d["iLsc"][a0 - 200:a0].mean(), "PL_start_kW": d["P_L"][a0] / 1e3, "PL_max_kW": d["P_L"][a:b].max() / 1e3,
                   "PL_recover_kW": d["P_L"][b] / 1e3, "ib_max_A": d["iLb"][a:b].max(), "vb_t_min_V": d["vb_t"][a:b].min(),
                   "cut_frac": float(np.mean(d["u"][a:b] < d["u_un"][a:b] - 1e-9)), "Pb_fall_kW": float((d["vb_t"] * d["iLb"])[a0:f].mean() / 1e3),
                   "Psc_fall_kW": float((d["v_sc_t"] * d["iLsc"])[a0:f].mean() / 1e3),
                   "Psc_rating_kW": float(800 * (d["vC_sc"][a0] - 800 * R) / 1e3), "isc_uv_limit_A": float((d["vC_sc"][a0] - VMIN) / R)})
    out["events_fine"] = ev
    E500 = 0.5 * C * VREF ** 2
    out["analytic"] = {"E_bus_500V_J": E500, "table": [{"dP_kW": p, "t_to_332V_ms": 1e3 * C * (VREF ** 2 - 332.0 ** 2) / 2 / (p * 1e3),
                       "t_to_250V_ms": 1e3 * C * (VREF ** 2 - 250.0 ** 2) / 2 / (p * 1e3)} for p in (1, 2, 5, 10, 20, 50, 100)]}
    json.dump(out, open(os.path.join(PROC, "r1_bus_collapse.json"), "w"), indent=1, default=float, ensure_ascii=False)
    print(json.dumps({"ev": ev, "an": out["analytic"]}, indent=1, default=float))
    for r in out["runs"]:
        print(r["label"], r["scale"], r["seed"], *(round(r[k], 3) for k in ("max_dev_V", "vdc_min_V", "t_e5_s", "t_e50_s", "ib_peak_A", "ib_over_1C_s", "sat_frac", "vsc_min_V", "abs_e_end_V")), len(r["events"]))


if __name__ == "__main__":
    main()
