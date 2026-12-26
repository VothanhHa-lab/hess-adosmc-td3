#!/usr/bin/env python3
"""Revision R1: terminal voltage v_sc used in place of v_C in Eqs. (7), (17), (18).

US06 x1.0 and x1.1, noise seed 101, A-DO-SMC, supervisors: fixed, filtered agents 11/22/33. 1 ms log.
(a) open loop on the logged run: P_rec(v_sc) - P_rec(v_C) with the controller's own cap and gains (noise-free signals);
(b) closed loop: same run with P_rec computed from v_sc,m + R_esr i_sc,m (prec_ir = 1);
(c) post-hoc diagnostic, NOT used for any design choice: agents behind a filter whose lower bound includes R_esr.
Output: data/processed/r1_vsc_terminal.json
"""
from multiprocessing import Pool
from r1_common import *  # noqa: F401,F403
from r1_common import CFG, PROC, ROOT, cycle_profile, json, np, os, run_episode
from evaluate import make_sup

P_ = lambda s, k: CFG[s][k]["value"]
CSC, R, KE, PM = P_("plant", "Csc"), P_("plant", "Resr"), P_("supervision", "kE"), P_("supervision", "Prec_max")
IS, IB, VMIN, PTR = P_("limits", "Iscmax"), P_("limits", "Ibmax"), P_("limits", "vscmin"), P_("vehicle", "P_trac_max")
ERES = CFG["agent"]["reserve_energy_J"]


def esr_floor(vb):
    """Eq. (17) and the v1 bound with the ohmic drop at the rated deficit current."""
    Pd = max(PTR - vb * IB, 0.0)
    v17 = np.sqrt((Pd / IS) ** 2 + 2 * ERES / CSC); v17r = np.sqrt((Pd / IS + R * IS) ** 2 + 2 * ERES / CSC)
    v1 = np.sqrt(VMIN ** 2 + 4 * Pd / CSC); v1r = np.sqrt((VMIN + R * IS) ** 2 + 4 * Pd / CSC)
    return v17, v17r, v1, v1r


def job(a):
    lab, kind, tag, sc, mode = a
    sup = make_sup(CFG, kind, tag); ov = {"load_scale": sc}
    if mode == "prec_ir":
        ov["prec_ir"] = 1
    if mode == "esr_floor":
        f = sup.filter; pr = f.project

        def project(prev, th, vb):
            th = pr(prev, th, vb); _, b, _, d = esr_floor(vb)
            th[1] = min(max(th[1], min(b, prev[1] + f.rv)), f.vsc_r[1])     # keeps the rate limit
            return th
        f.project = project
        type(f).__call__ = lambda self, p, x, vb: self.project(p, self.map_action(x), vb)
    ep, s = run_episode(CFG, 3, cycle_profile("us06", CFG, ROOT), sup, seed=101, log_every=20, overrides=ov, n_sub=5)
    d = ep.log_dict(); vC, i, vr = d["vC_sc"], d["iLsc"], d["vsc_ref"]; vt = vC - R * i
    raw = lambda v: KE * 0.5 * CSC * (vr ** 2 - v ** 2)
    pt, pc = np.clip(raw(vt), -PM, PM), np.clip(raw(vC), -PM, PM); dp = pt - pc; dt = 1e-3
    s.update({"isc_absmax_A": np.abs(i).max(), "isc_abs_p99_A": np.percentile(np.abs(i), 99), "isc_absmean_A": np.abs(i).mean(),
              "dv_max_V": (R * np.abs(i)).max(), "dv_rms_V": float(np.sqrt(np.mean((R * i) ** 2))),
              "dPrec_max_W": np.abs(dp).max(), "dPrec_rms_W": float(np.sqrt(np.mean(dp ** 2))), "dPrec_mean_W": dp.mean(),
              "dPrec_unsat_max_W": np.abs(raw(vt) - raw(vC)).max(), "Prec_absmean_W": np.abs(pt).mean(), "Prec_cap_frac": np.mean(np.abs(pt) >= PM - 1e-6),
              "E_abs_kJ": np.abs(dp).sum() * dt / 1e3, "E_net_kJ": dp.sum() * dt / 1e3, "Prec_E_abs_kJ": np.abs(pt).sum() * dt / 1e3,
              "E_state_err_max_kJ": (0.5 * CSC * np.abs(vC ** 2 - vt ** 2)).max() / 1e3, "ESR_loss_kJ": (R * i ** 2).sum() * dt / 1e3,
              "Esc_through_kJ": np.abs(vt * i).sum() * dt / 1e3, "PL_E_abs_kJ": np.abs(d["P_L"]).sum() * dt / 1e3, "vsc_t_min_V": vt.min(),
              "vscref_mean_V": vr.mean()})
    return {"label": lab, "scale": sc, "mode": mode, **s}


def main():
    S = [("Fixed supervisor", "fixed", None)] + [(f"Agent {g} + filter v2", "filterv2", f"td3_filterv2_seed{g}") for g in (11, 22, 33)]
    jobs = [(*s, sc, m) for s in S for sc in (1.0, 1.1) for m in ("base", "prec_ir")] + [(*s, sc, "esr_floor") for s in S[1:] for sc in (1.0, 1.1)]
    with Pool(2) as pool:
        runs = pool.map(job, jobs, chunksize=1)
    k = KE * 0.5 * CSC
    bnd = [{"vC_V": v, "i_A": i, "dv_V": R * i, "dP_unsat_W": k * abs(v ** 2 - (v - R * i) ** 2), "dE_kJ": 0.5 * CSC * abs(v ** 2 - (v - R * i) ** 2) / 1e3}
           for v in (230.7, 312.5, 375.0) for i in (100, 400, 800)]
    ocv = P_("plant", "ocv_nom"); vb = ocv - P_("plant", "R0b") * IB
    fl = {f"{x:.1f}": dict(zip(("v17", "v17_esr", "v1", "v1_esr"), map(float, esr_floor(x)))) for x in (vb, ocv)}
    json.dump({"doc": __doc__, "bound": bnd, "floor_vs_vb": fl, "runs": runs}, open(os.path.join(PROC, "r1_vsc_terminal.json"), "w"), indent=1, default=float, ensure_ascii=False)
    print(json.dumps([bnd, fl], indent=0, default=float))
    for r in runs:
        print(r["label"], r["scale"], r["mode"], {x: round(float(r[x]), 3) for x in ("max_dev_V", "ib_rms_A", "vsc_min_V", "vsc_final_V", "isc_absmax_A", "dPrec_max_W", "dPrec_rms_W", "E_abs_kJ", "E_net_kJ", "Prec_E_abs_kJ", "ESR_loss_kJ", "Esc_through_kJ", "vscref_mean_V")})


if __name__ == "__main__":
    main()
