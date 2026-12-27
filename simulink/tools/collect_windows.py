#!/usr/bin/env python3
"""Reduce simulink/results/sim_*.mat (written by run_all.m, about 70 MB, not in the repository) to two small files:
window_summary.csv (Table S13) and figure_traces.npz (Figures S1 and S3; the plotted part of each signal, not resampled).

    python simulink/tools/collect_windows.py [folder with the .mat files]
File names are sim_<window>_c<controller code>_lam<lambda>.mat."""
import csv, glob, os, re, sys
import numpy as np, scipy.io as sio

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results"); SRC = sys.argv[1] if len(sys.argv) > 1 else OUT
F = ("max_dev_V", "max_dev_python_V", "rms_e_V", "rms_e_python_V", "min_vdc_V", "rms_du_A", "n_samples", "n_sat", "n_sat_python", "n_outside", "n_outside_python", "max_abs_diff_V")
rows = []
for f in sorted(glob.glob(os.path.join(glob.escape(SRC), "sim_*.mat"))):
    w, c, l = re.fullmatch(r"sim_(\w\d)_c(\d+)_lam(\d+)\.mat", os.path.basename(f)).groups()
    s = sio.loadmat(f, squeeze_me=True, struct_as_record=False)["s"]
    rows.append([w, int(c), int(l)] + [repr(getattr(s, k)) if isinstance(getattr(s, k), float) else getattr(s, k) for k in F])
if not rows: sys.exit(f"no sim_*.mat in {SRC}")
with open(os.path.join(OUT, "window_summary.csv"), "w", newline="") as h:
    w = csv.writer(h, lineterminator="\n"); w.writerow(("window", "controller_code", "lambda_per_s") + F); w.writerows(sorted(rows))
print(len(rows), "windows")

L = "vdc iLb iLsc vC soc P_L u u_un Dhat ks phi s iLb_ref iLsc_ref P_rec d_b d_sc vsc_t vb_t D_true Dtil_env reach_ratio level P_avail P_star tau_b vsc_ref lambda lam_k".split()
load = lambda w, c, l: sio.loadmat(os.path.join(SRC, f"sim_{w}_c{c}_lam{l}.mat"), squeeze_me=True, struct_as_record=False); Z = {}
for w, (a, b) in {"W1": (445.85, 446.2), "W2": (298.85, 300.15)}.items():
    for l in (100, 250, 800):
        for c in (1, 2, 3, 4, 5, 10):
            m = load(w, c, l); t = m["t0"] + np.arange(len(m["vdc"])) * m["P"].Ts; q = (t >= a) & (t <= b)
            Z[f"t_{w}"] = t[q]; Z[f"e_{w}_c{c}_lam{l}"] = (m["vdc"][q] - 500).astype("f4")
for w in ("W1", "S1", "S2"):
    m = load(w, 10, 150); P = m["P"]; Z[f"tlog_{w}"] = m["t0"] + np.arange(len(m["log"])) * m["dt_log"]
    for k in ("vsc_t", "vC", "iLsc", "vsc_ref"): Z[f"{k}_{w}"] = m["log"][:, L.index(k)].astype("f4")
Z.update({f"P_{k}": getattr(P, k) for k in ("Csc", "kE", "Prec_max", "vscmin")})
np.savez_compressed(os.path.join(OUT, "figure_traces.npz"), **Z); print("figure_traces.npz")
