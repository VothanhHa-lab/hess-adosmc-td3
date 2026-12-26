#!/usr/bin/env python3
"""Figures S1-S4 of the supplementary material, from stored files. No simulation is run and no signal is smoothed.

    python scripts/make_supplement_figures.py          all four
    python scripts/make_supplement_figures.py S4       only the named figures
Output: results/figures/figS<n>_*.pdf and .png. Figures S1-S3 show Simulink results (MATLAB R2026b): figure_traces.npz and
study_reaching.csv in simulink/results. Figure S4 shows the validation scores stored with the agents in data/agents.
"""
import csv, json, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SIM, OUT = os.path.join(ROOT, "simulink", "results"), os.path.join(ROOT, "results", "figures")
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "stix", "font.size": 9, "axes.titlesize": 9, "legend.fontsize": 8, "axes.grid": True, "grid.color": "0.6", "grid.alpha": .3, "grid.linewidth": .5,
                     "lines.linewidth": 1.3, "axes.formatter.useoffset": False, "pdf.fonttype": 42, "path.simplify": False})
CB, CR = "#00519c", "#c43c00"


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    for e in ("pdf", "png"): fig.savefig(os.path.join(OUT, f"{name}.{e}"), dpi=300)
    plt.close(fig); print("results/figures/" + name, flush=True)


def figS1():
    Z = np.load(os.path.join(SIM, "figure_traces.npz")); f, ax = plt.subplots(2, 3, figsize=(7.1, 4.7), layout="constrained")
    for i, w in enumerate(("W1", "W2")):
        for j, l in enumerate((100, 250, 800)):
            a, t = ax[i, j], Z[f"t_{w}"]; e = lambda c: Z[f"e_{w}_c{c}_lam{l}"]; q = np.linspace(0, len(t) - 1, 12).astype(int)[1:-1]
            h = [a.plot(t, e(1), "--", c=CB)[0], a.plot(t, e(3), "-.", c=CR)[0], a.plot(t, e(4), c="0.72", lw=4.5)[0], a.plot(t, e(2), "k", lw=1)[0],
                 a.plot(t[q], e(5)[q], "o", mfc="none", mec="#00703c", ms=5)[0], a.plot(t, e(10), c="#7b1fa2", lw=1.6)[0]]
            a.set_xlim(t[0], t[-1]); a.set_title(f"({'abcdef'[3 * i + j]}) {w}, $\\lambda$ = {l} s$^{{-1}}$"); a.locator_params(axis="x", nbins=4)
            if j == 0: a.set_ylabel("Error $e$ (V)")
            if i == 1: a.set_xlabel("Time (s)")
    f.legend(h, ["PI", "DO-SMC, 120 V/s", "A-DO-SMC, submitted", "DOB-PI", "DO-SMC, 2600 V/s", "DOB-AG, proposed"], loc="outside upper center", ncol=3, frameon=False)
    save(f, "figS1_simulink_error")


def figS2():
    rows = list(csv.DictReader(x for x in open(os.path.join(SIM, "study_reaching.csv")) if x[0] != "#")); lam = [100, 150, 250, 800]; x = np.arange(4)
    g = lambda w, c, k: np.array([next((float(r[k]) for r in rows if r["window"] == w and c in r["controller"] and int(r["lambda_1ps"]) == l), np.nan) for l in lam])
    f, ax = plt.subplots(2, 2, figsize=(7.1, 5.2), layout="constrained"); A, B = "(proposed)", "(scaled layer)"
    K = (("max_abs_Dtil_true_Vps", r"$\max|D-\hat D|$ (V/s)"), ("median_estimate_eps_Vps", r"Median of $\varepsilon$ (V/s)"), ("min_ratio_ks_Dtil_50us", r"$\min\, k_s/|D-\hat D|$"), ("max_abs_s_over_phi", r"$\max |s|/\phi$"))
    for i, (a, (k, lab)) in enumerate(zip(ax.flat, K)):
        for w, c, st, col, mf, n in (("N1", A, "o-", "k", "k", "proposed, noise off"), ("W1", A, "^--", CR, CR, "proposed, noise on"), ("N1", B, "s-.", CB, "none", "submitted, noise off"), ("W1", B, "v:", "0.35", "none", "submitted, noise on")):
            y = g(w, c, k); q = np.isfinite(y); a.plot(x[q], y[q], st, c=col, mfc=mf, label=n)
        if i > 1: a.axhline(1, c="k", lw=.9, ls=(0, (6, 3)))
        a.set_xticks(x, lam); a.set_xlim(-.2, 3.2); a.set_ylabel(lab); a.set_xlabel(r"$\lambda$ (s$^{-1}$)"); a.set_title(f"({'abcd'[i]})")
        if i != 2: a.set_ylim(0)
    f.legend(*ax[0, 0].get_legend_handles_labels(), loc="outside upper center", ncol=4, frameon=False)
    save(f, "figS2_reaching_condition")


def figS3():
    Z = np.load(os.path.join(SIM, "figure_traces.npz")); C, kE, PM, vmin = (float(Z["P_" + k]) for k in ("Csc", "kE", "Prec_max", "vscmin"))
    f, ax = plt.subplots(4, 3, figsize=(7.1, 7.2), layout="constrained", sharex="col"); E = lambda v: .5 * C * v ** 2
    for j, (w, title) in enumerate((("W1", "W1: US06"), ("S1", "S1: US06×1.1, previous TD3"), ("S2", "S2: US06×1.1, MPC-EMS"))):
        t, vt, vc, i, vr = (Z[f"{k}_{w}"].astype(float) for k in ("tlog", "vsc_t", "vC", "iLsc", "vsc_ref")); a = ax[:, j]; rec = lambda v: np.clip(kE * (E(vr) - E(v)), -PM, PM) / 1e3
        a[0].plot(t, vt, c=CR, lw=.9); a[0].plot(t, vc, "--", c=CB)
        if w[0] == "S": a[0].axhline(vmin, c="k", ls=":")
        a[1].plot(t, i, "k", lw=.9); a[2].plot(t, 100 * (E(vt) / E(vc) - 1), "k", lw=.9); a[3].plot(t, rec(vt), c=CR, lw=.9); a[3].plot(t, rec(vc), "--", c=CB)
        for r in range(4): a[r].set_title(f"({'abcdefghijkl'[3 * r + j]})" + (" " + title if r == 0 else ""))
        a[3].set_xlabel("Time (s)"); a[3].set_xlim(t[0], t[0] + 3)
    for r, s in enumerate(("Voltage (V)", "$i_{sc}$ (A)", "Energy error (%)", "$P_{rec}$ (kW)")): ax[r, 0].set_ylabel(s)
    f.align_ylabels(); ln = plt.Line2D
    f.legend([ln([], [], c=CB, ls="--"), ln([], [], c=CR), ln([], [], c="k", ls=":")], ["$v_C$, or $P_{rec}$ from $v_C$", "$v_{sc}$, or $P_{rec}$ from $v_{sc}$", "$v_{sc,min}$"], loc="outside upper center", ncol=3, frameon=False)
    save(f, "figS3_terminal_internal_voltage")


def figS4():
    f, ax = plt.subplots(1, 2, figsize=(7.1, 3.1)); B = json.load(open(os.path.join(ROOT, "data", "processed", "validation_baselines.json")))
    for a, kind, seeds in ((ax[0], "filterv2", (11, 22, 33, 44, 55, 66, 77, 88, 99, 110)), (ax[1], "nofilter", (11, 22, 33))):
        for s, m in zip(seeds, "osv^D<>pX*"):
            v = json.load(open(os.path.join(ROOT, "data", "agents", f"td3_{kind}_seed{s}.json")))["validation"]
            a.plot([q["episode"] for q in v], [q["val_return_per_step"] for q in v], "-" + m, ms=3, lw=.8, label=f"seed {s}")
        a.set_xlabel("Training episode"); a.legend(fontsize=6, ncol=2)
    ax[0].axhline(B["fixed"], color="k", ls="--", lw=.8); ax[0].axhline(B["rule"], color="0.4", ls=":", lw=1); ax[0].set_ylabel("Validation reward per decision")
    ax[0].set_title("(a) With filter; dashed: fixed, dotted: SOC rule", fontsize=8); ax[1].set_title("(b) Without filter", fontsize=8); f.tight_layout(); save(f, "figS4_validation")


if __name__ == "__main__":
    for n in sys.argv[1:] or ("S1", "S2", "S3", "S4"): globals()["fig" + n]()
