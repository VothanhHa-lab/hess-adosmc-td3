#!/usr/bin/env python3
"""Figures 3-7 of the paper. Figures 3, 4, 6 and 7 rerun the simulations they show (noise seed 101); Figure 5 only reads stored results.

    python scripts/make_figures.py          all figures, about three minutes
    python scripts/make_figures.py 5        only Figure 5
Output: results/figures/fig<n>_*.pdf and .png. Figures 1-2 are block and circuit diagrams, see make_diagrams.py.
"""
import copy, json, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "src"), os.path.join(ROOT, "scripts")]
from r1_rta import CFG, RTASupervisor  # noqa: E402
from evaluate import make_sup  # noqa: E402
from hess.cycles import cycle_profile  # noqa: E402
from hess.env import Episode, run_episode  # noqa: E402
from hess.kernel_sup import NLOG  # noqa: E402
from hess.supervisors import FixedSupervisor  # noqa: E402

OUT = os.path.join(ROOT, "results", "figures")
R, VMIN, IB, lm = CFG["plant"]["Resr"]["value"], CFG["limits"]["vscmin"]["value"], CFG["limits"]["Ibmax"]["value"], CFG["limits"]
plt.rcParams.update({"font.family": "serif", "font.size": 8, "legend.fontsize": 7, "axes.grid": True, "grid.alpha": .3, "grid.linewidth": .5, "pdf.fonttype": 42})
lin = lambda k: {"phi": 0.5, "ks": 0.5 * k}      # linear feedback of slope k'


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    for e in ("pdf", "png"): fig.savefig(os.path.join(OUT, f"{name}.{e}"), dpi=300, bbox_inches="tight")
    plt.close(fig); print("results/figures/" + name, flush=True)


def run(ctrl, lam, ov, noise=True, ks=None):
    cfg = copy.deepcopy(CFG); cfg["control"]["lam"]["value"] = float(lam)
    ov = dict(ov, **({} if noise else {"sig_v": 0., "sig_i": 0.}))
    if ks: ov["ks"] = ks
    ep, s = run_episode(cfg, ctrl, cycle_profile("us06", CFG, ROOT), FixedSupervisor(cfg), seed=101, log_every=20, overrides=ov, n_sub=5)
    return ep.log_dict(), s
err = lambda d: d["vdc"] - CFG["control"]["vref"]["value"]
W = (298.5, 302.5)

def fig3():
    dob = (5, lin(240)); C = [("DO-SMC, 120 V/s", (1, {"phi": .5}), 120., "0.65", "-", 1.0), ("DOB-PI (coincides with scaled layer)", dob, None, "k", "--", 1.0), ("DOB-AG, proposed (φ₀ = 1.75 V)", (3, {"phi0": 1.75}), None, "tab:blue", "-", 1.2)]
    D = [(n, run(c[0], 150, c[1], ks=ks)[0], col, ls, lw) for n, c, ks, col, ls, lw in C]
    fig, ax = plt.subplots(2, 2, figsize=(7.2, 4.6))
    for a in (ax[0, 0], ax[0, 1]):
        for n, d, col, ls, lw in D: a.plot(d["t"], err(d), ls, color=col, lw=lw if a is ax[0, 1] else .7, label=n)
        a.set_ylabel("e (V)"); a.set_xlabel("Time (s)")
    ax[0, 1].set_xlim(*W); ax[0, 1].set_ylim(-2.4, 2.4); ax[0, 1].set_xticks([299, 300, 301, 302]); ax[0, 0].legend(loc="lower left", fontsize=6.3)
    ax[0, 0].set_title("(a) US06, λ = 150 s⁻¹, with noise", fontsize=8); ax[0, 1].set_title("(b) Enlarged view, 298.5–302.5 s", fontsize=8)
    d, _ = run(3, 150, {"phi0": 1.75}, noise=False); m = (d["t"] >= W[0]) & (d["t"] <= W[1])
    a = ax[1, 0]; a.semilogy(d["t"][m], d["ks"][m], color="tab:blue", label="$k_s$"); a.semilogy(d["t"][m], np.maximum(np.abs(d["Dtrue"] - d["Dhat"])[m], 1), "k--", lw=.9, label="$|\\tilde D|$")
    a.set_ylim(1, 3e3); a.set_ylabel("V/s"); a.set_xlabel("Time (s)"); a.legend(); a.set_title("(c) Without noise: gain and observation error", fontsize=8)
    a = ax[1, 1]; a.plot(d["t"][m], d["ks"][m] / 1.75, color="tab:blue", label="without noise")
    dn = D[2][1]; mn = (dn["t"] >= W[0]) & (dn["t"] <= W[1]); a.plot(dn["t"][mn], dn["ks"][mn] / 1.75, color="0.6", lw=.7, label="with noise", zorder=1)
    a.axhline(240, color="k", ls="--", lw=.9, label="$k'$ of DOB-PI"); a.set_ylabel("$k_s/\\phi_0$ (s⁻¹)"); a.set_xlabel("Time (s)"); a.legend(); a.set_title("(d) Feedback slope", fontsize=8)
    fig.tight_layout(); save(fig, "fig3_tier1")

def fig4():
    V = [("DOB-AG, proposed (φ₀ = 1.75 V)", 3, {"phi0": 1.75}, "tab:blue", "-"), ("A-DO-SMC, scaled layer (submitted)", 3, {**lin(240), "phi0": 0.0}, "k", "--"),
         ("DO-ASMC, tuned", 4, {"as_eps": .25, "as_gam": 1e3, "phi0": .5}, "tab:red", "-"), ("DO-ASMC, bounded", 4, {"as_eps": .25, "as_gam": 1e4, "phi0": .5, "as_kmax": 1200., "as_taus": .002}, "tab:orange", "-.")]
    fig, ax = plt.subplots(2, 2, figsize=(7.2, 4.6), sharex="row")
    for j, l in enumerate(("100", "250")):
        for n, c, ov, col, ls in V:
            d, s = run(c, l, ov); print(l, n, round(s["max_dev_V"], 3), s["sat_frac"])
            b = 200; k = len(d["t"]) // b * b; t = d["t"][:k].reshape(-1, b)[:, 0]
            if n != "A-DO-SMC, scaled layer (submitted)": ax[0, j].semilogy(t, d["ks"][:k].reshape(-1, b).max(1), ls, color=col, lw=.8, label=n, zorder=4 if "proposed" in n else 2)
            m = (d["t"] >= W[0]) & (d["t"] <= W[1]); ax[1, j].plot(d["t"][m], err(d)[m], ls, color=col, lw=1.3 if "proposed" in n else .9, label=n, zorder=4 if "proposed" in n else 2)
        ax[0, j].axhline(1200, color="tab:orange", lw=.6, ls=":"); ax[0, j].set_title(f"({'ab'[j]}) λ = {l} s⁻¹", fontsize=8); ax[1, j].set_title(f"({'cd'[j]}) λ = {l} s⁻¹", fontsize=8); ax[0, j].set_xlabel("Time (s)"); ax[1, j].set_xlabel("Time (s)"); ax[1, j].set_ylim(*((-8.5, 8.5) if l == "100" else (-3, 3)))
    ax[0, 0].set_ylabel("$k_s$ or $K$ (V/s)"); ax[1, 0].set_ylabel("e (V)")
    h, lb = ax[1, 0].get_legend_handles_labels(); fig.legend(h, lb, loc="lower center", ncol=2, bbox_to_anchor=(.5, -.09), frameon=False); fig.tight_layout(); save(fig, "fig4_do_asmc")

def fig5():
    Q = os.path.join(ROOT, "outer_loop_study", "results"); X = {}
    for n in ("x4.jsonl", "x8.jsonl"):
        for r in map(json.loads, open(os.path.join(Q, n))): X[r["k"]] = r["r"]
    M = json.load(open(os.path.join(Q, "lock.json"))); T = {r["k"]: r["r"] for r in map(json.loads, open(os.path.join(Q, "x9_test.jsonl")))}
    fam = lambda j: ("DOB-PI, second-order NDO" if j["ov"].get("obs2") else "DOB-PI") if j["ctrl"] == 5 else {1: "DO-SMC", 2: "Robust MPC", 4: "DO-ASMC"}.get(j["ctrl"]) or ("Varying gain, adaptive λ" if j["ov"].get("lk") and j["ov"].get("phi0") else "Varying gain, fixed λ" if j["ov"].get("phi0") else None)
    ST = {"DOB-PI": ("o", "0.35"), "DOB-PI, second-order NDO": ("^", "tab:green"), "DO-SMC": ("x", "tab:brown"), "DO-ASMC": ("v", "tab:red"), "Robust MPC": ("s", "tab:purple"), "Varying gain, fixed λ": ("D", "tab:blue"), "Varying gain, adaptive λ": ("+", "tab:orange")}
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.9)); P = {k: [] for k in ST}; sub = None
    for k, r in X.items():
        j = json.loads(k); f = fam(j)
        if j["ctrl"] == 3 and not j["ov"]: sub = r
        if f and r["status"] == "ok" and r["sat_frac"] == 0: P[f].append((r["rms_du_A"], r["max_dev_V"]))
    for f, (mk, c) in ST.items():
        p = np.array(P[f]); ax[0].plot(p[:, 0], p[:, 1], mk, color=c, ms=2.8, mew=.7, alpha=.65, ls="none", label=f); print(f, len(p))
    ax[0].axvline(1.02 * sub["rms_du_A"], color="k", ls=":", lw=.9); ax[0].set_xlim(.2, 2.2); ax[0].set_ylim(.2, 8); ax[0].set_title("(a) NREL13, 54 s window (tuning)", fontsize=7.3)
    for a, it, nm in ((ax[1], "us06", "(b) US06 (test)"), (ax[2], "wltc_high_3b", "(c) WLTC high (test)")):
        for n, f in (("DOB-PI", None), ("DOB-PI+NDO2", None), ("DO-SMC", None), ("DO-ASMC", None), ("MPC", None), ("FL-NDO1", None), ("NEW", None)):
            c, o, l = M[n]; mk, col = ST[fam({"ctrl": c, "ov": o})]
            v = [T[json.dumps({"ctrl": c, "item": it, "scale": 1.0, "lam": l, "seed": s, "ov": o}, sort_keys=True)] for s in (101, 102, 103)]
            y = [x["max_dev_V"] for x in v]; a.errorbar(np.mean([x["rms_du_A"] for x in v]), np.mean(y), yerr=[[np.mean(y) - min(y)], [max(y) - np.mean(y)]], fmt=mk, color=col, ms=9 if n == "FL-NDO1" else 5, mec="k" if n == "FL-NDO1" else col, capsize=2, lw=.8)
        a.set_title(nm, fontsize=7.3); a.set_xlim(.5, .9)
    ax[1].set_ylim(0, 1.7); ax[2].set_ylim(0, .4)
    for a in ax: a.set_xlabel("RMS Δu (A)"); a.grid(True, which="both", alpha=.25, lw=.5)
    ax[0].set_yscale("log"); ax[0].set_ylabel("max|e| (V)")
    h, lb = ax[0].get_legend_handles_labels(); fig.legend(h, lb, loc="lower center", ncol=4, bbox_to_anchor=(.5, -.13), frameon=False, fontsize=6.5); fig.tight_layout(); save(fig, "fig5_tradeoff")


def fig6():
    """US06, 10 ms log; the TD3 agent is the one with the median validation score of the three agents logged in the evaluation."""
    val = {a: json.load(open(os.path.join(ROOT, f"data/agents/td3_filterv2_seed{a}.json")))["best_val_return_per_step"] for a in (11, 22, 33)}; m = sorted(val, key=val.get)[1]; print("median", m, val)
    D = [("fixed", "fixed", "0.45", "-"), ("SOC rule", "rule", "tab:green", "--"), ("MPC-EMS, held load", "MPC-EMS (persistence)", "tab:orange", "-."), (f"TD3 + filter, seed {m}", f"TD3 + filter v2 [s{m}]", "tab:blue", "-")]
    LOG = {}
    for l, k, tag in (("fixed", "fixed", None), ("SOC rule", "rule", None), ("MPC-EMS, held load", "mpcp", None), (D[3][0], "filterv2", f"td3_filterv2_seed{m}")):
        ep, _ = run_episode(CFG, 3, cycle_profile("us06", CFG, ROOT), make_sup(CFG, k, tag), seed=101, log_every=200, overrides={"load_scale": 1.0}, n_sub=5); LOG[l] = ep.log_dict()
    fig, ax = plt.subplots(5, 1, figsize=(7.0, 7.4), sharex=True); d0 = LOG["fixed"]; ax[0].plot(d0["t"], d0["P_L"] / 1e3, "k", lw=.6)
    for l, _, c, ls in D:
        d = LOG[l]; t = d["t"]; ax[1].plot(t, d["vC_sc"], ls, color=c, lw=.9, label=l); ax[1].plot(t, d["vsc_ref"], ":", color=c, lw=.8); ax[2].plot(t, d["taub"], ls, color=c, lw=.8); ax[3].plot(t, d["lam"], ls, color=c, lw=.8); ax[4].plot(t, d["iLb"], ls, color=c, lw=.6)
    ax[2].set_yscale("log")
    for a, y, k in zip(ax, ("$P_L$ (kW)", "$v_C$, $v_{sc,ref}$ (V)", "$\\tau_b$ (s)", "$\\lambda$ (s⁻¹)", "$i_b$ (A)"), "abcde"): a.set_ylabel(y); a.set_title(f"({k})", loc="left", fontsize=8)
    ax[4].set_xlabel("Time (s)"); h, lb = ax[1].get_legend_handles_labels(); fig.legend(h, lb, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(.5, -.02)); fig.align_ylabels(); fig.tight_layout(rect=(0, .02, 1, 1))
    save(fig, "fig6_supervisors")


def fine(kind, tag, t0, t1, rta=False):
    ep = Episode(CFG, 3, cycle_profile("us06", CFG, ROOT), 101, overrides={"load_scale": 1.1}, log_every=20, n_sub=5)
    ep.log = np.full((int((t1 - t0) * 2e3) + 4000, NLOG), np.nan); ep.log_every = 0
    s = make_sup(CFG, kind, tag); s = RTASupervisor(CFG, s, 0.0) if rta else s; s.reset(); o = ep.obs()
    while ep.k * ep.Ts < t1 - 1e-9:
        ep.log_every = 10 if ep.k * ep.Ts >= t0 - 1e-9 else 0
        th, _ = s.decide(o, ep.info()); o, _, _, _ = ep.step(th)
    return ep.log_dict()


def fig7():
    W = [("filterv2", "td3_filterv2_seed110", 576.0, 579.0, "TD3 + filter, seed 110"), ("mpcv", None, 299.2, 300.2, "MPC-EMS, load preview")]
    fig, ax = plt.subplots(4, 2, figsize=(7.1, 7.6), sharex="col")
    for j, (k, tag, a, b, lab) in enumerate(W):
        d = fine(k, tag, a, b); t = d["t"]; vt = d["vC_sc"] - R * d["iLsc"]; Pc = (IB * d["vb_t"] + VMIN * np.clip((d["vC_sc"] - VMIN) / R, 0, lm["Iscmax"]["value"])) / 1e3
        A = ax[:, j]; A[0].plot(t, d["P_L"] / 1e3, "k", lw=1, label="$P_L$"); A[0].plot(t, Pc, "--", color="tab:orange", lw=1, label="$P_{cont}$")
        A[1].plot(t, d["vdc"], color="tab:blue", lw=.9, label="$v_{dc}$"); A[1].plot(t, d["vb_t"], "k--", lw=.8, label="$v_b$")
        A[2].plot(t, vt, color="0.6", lw=.5, label="$v_{sc}$"); A[2].plot(t, d["vC_sc"], color="tab:green", lw=1, label="$v_C$"); A[2].axhline(VMIN, color="k", ls=":", lw=.9, label="$v_{sc,min}$")
        A[3].plot(t, d["iLsc"], color="0.6", lw=.5, label="$i_{sc}$"); A[3].plot(t, d["iLb"], color="tab:red", lw=1, label="$i_b$"); A[3].axhline(IB, color="k", ls=":", lw=.9, label="$I_{b,max}$")
        if j == 0:
            r = fine(k, tag, a, b, True); A[1].plot(r["t"], r["vdc"], "-.", color="tab:purple", lw=1, label="$v_{dc}$, with RTA"); A[2].plot(r["t"], r["vC_sc"], "-.", color="tab:purple", lw=1, label="$v_C$, with RTA")
        A[0].set_title(lab, fontsize=8.5); A[3].set_xlabel("Time (s)"); A[0].set_xlim(a, b)
        for q in A: q.legend(loc="best", ncol=2, framealpha=.85)
    for i, y in enumerate(("Power (kW)", "Bus voltage (V)", "SC voltage (V)", "Current (A)")): ax[i, 0].set_ylabel(y)
    for a, k in zip(ax.flat, "abcdefgh"): a.text(.01, 1.02, f"({k})", transform=a.transAxes, fontsize=8)
    fig.align_ylabels(); fig.tight_layout()
    save(fig, "fig7_voltage_sags")

if __name__ == "__main__":
    F = {"3": fig3, "4": fig4, "5": fig5, "6": fig6, "7": fig7}
    for n in sys.argv[1:] or F: F[n]()
