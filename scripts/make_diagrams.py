#!/usr/bin/env python3
"""Figures 1 (two-tier architecture) and 2 (HESS circuit). Usage: python scripts/make_diagrams.py; output: results/figures/fig1_architecture.*, fig2_circuit.*"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Polygon, Rectangle

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "figures"); os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral", "DejaVu Serif"], "mathtext.fontset": "stix",
                     "pdf.fonttype": 42, "font.size": 8.5})
K = "black"


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"{name}.{ext}"), dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


# ------------------------------------------------------------------ Figure 1
def fig1():
    fig, ax = plt.subplots(figsize=(7.4, 4.75))
    ax.set_xlim(0, 148); ax.set_ylim(0, 95); ax.set_aspect("equal"); ax.axis("off")

    def box(x, y, w, h, txt, fc="white", fs=7.6, lw=0.9):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.1", fc=fc, ec=K, lw=lw, zorder=3))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, zorder=4, linespacing=1.3)

    def group(x, y, w, h, txt, ls="--", fc="none", right=False):
        ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec="0.35", lw=0.8, ls=ls, zorder=1))
        ax.text(x + w - 1 if right else x + 1, y + h - 1, txt, ha="right" if right else "left", va="top", fontsize=7.3, style="italic", zorder=4)

    def line(pts, arrow=True, ls="-", lw=0.95):
        xs, ys = zip(*pts)
        if arrow:
            ax.plot(xs[:-1], ys[:-1], color=K, lw=lw, ls=ls, zorder=2, solid_capstyle="butt")
            ax.annotate("", xy=pts[-1], xytext=pts[-2], zorder=5,
                        arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.34", lw=lw, ls=ls, color=K, shrinkA=0, shrinkB=0))
        else:
            ax.plot(xs, ys, color=K, lw=lw, ls=ls, zorder=2)

    def lab(x, y, t, ha="center", va="center", fs=7.6):
        ax.text(x, y, t, ha=ha, va=va, fontsize=fs, zorder=6)

    # tier 2
    group(1, 71, 146, 23, r"Tier 2: supervision, one decision every $\Delta_a = 0.1$ s", fc="0.965")
    box(18, 74, 34, 12, "Supervisor\n(TD3 or MPC-EMS)", "white")
    box(82, 74, 42, 12, "Safety filter $\\Pi_{\\mathcal{S}}$\nbox, rate and reserve bounds", "0.86")
    line([(52, 80), (82, 80)]); lab(67, 82.4, r"proposed $\theta(a_j)$")
    # tier 1
    group(1, 27, 146, 40.5, r"Tier 1: fast control, every $T_s = 50\ \mu$s", right=True)
    group(13, 30, 63, 32.5, "Outer voltage loop", right=True)
    group(80, 30, 27, 32.5, "Power allocation")
    group(111, 30, 34, 32.5, "Inner current loops")
    ax.add_patch(Circle((8, 41), 1.9, fc="white", ec=K, lw=0.9, zorder=3)); lab(8, 41, r"$\Sigma$", fs=7.5)
    box(18, 34, 23, 14, "Disturbance\nobserver and\nerror envelope")
    box(51, 34, 22, 14, "Adaptive-gain\nfeedback +\nlimits")
    box(82, 34, 23, 14, "Low-pass $\\tau_b$,\n$P_{rec}$, limits,\nreassignment")
    box(116, 45, 27, 8.5, "Battery PI + FF")
    box(116, 33, 27, 8.5, "SC PI + FF")
    line([(8, 49), (8, 42.9)]); lab(8, 51, r"$v_{dc}^{*}$"); lab(9.6, 44.6, r"$-$", fs=7); lab(9.8, 37.6, "+", fs=7)
    line([(9.9, 41), (18, 41)]); lab(15.2, 43, r"$e$")
    line([(41, 41), (51, 41)]); lab(46, 43.2, r"$\hat D,\ \varepsilon$")
    line([(73, 41), (82, 41)]); lab(78, 43.2, r"$u$")
    line([(105, 45), (109, 45), (109, 49.2), (116, 49.2)]); lab(113.4, 51.3, r"$i_b^{*}$")
    line([(105, 37.2), (116, 37.2)]); lab(113.4, 39.4, r"$i_{sc}^{*}$")
    # applied u back to the observer
    line([(77.6, 41), (77.6, 31.6), (29.5, 31.6), (29.5, 34)], ls="-", lw=0.8)
    ax.plot([77.6], [41], "o", ms=2.4, color=K, zorder=6)
    # filter outputs
    line([(88, 74), (88, 69.2), (29.5, 69.2), (29.5, 48)]); lab(31, 55.4, r"$\lambda$ (bumpless)", ha="left")
    line([(102.6, 74), (102.6, 48)]); lab(103.8, 69.2, r"$\tau_b,\ v_{sc,ref}$", ha="left")
    # plant
    box(16, 5, 128, 11, "HESS plant: battery and SC boost converters, $C_{dc}$, traction load $P_L(t)$  (Figure 2)", "0.93", fs=8.2)
    line([(143, 49.2), (145.8, 49.2), (145.8, 20.5), (137, 20.5), (137, 16)]); line([(129.5, 33), (129.5, 16)])
    lab(136, 22.3, r"$d_b$"); lab(127.4, 22.3, r"$d_{sc}$")
    # measurements
    line([(16, 10.5), (8, 10.5), (8, 39.1)]); lab(9, 21, r"$v_{dc}$", ha="left")
    line([(94, 16), (94, 34)]); lab(95.2, 21.6, "$v_{dc},v_b,v_{sc},i_b,i_{sc}$\n(to all tier-1 blocks)", ha="left", fs=6.9)
    # observations to supervisor
    line([(8, 21), (4, 21), (4, 80), (18, 80)], ls="--"); ax.plot([8], [21], "o", ms=2.4, color=K, zorder=6)
    lab(11, 82.4, "observation", fs=6.9)
    save(fig, "fig1_architecture")


# ------------------------------------------------------------------ Figure 2
def fig2():
    fig, ax = plt.subplots(figsize=(7.4, 4.5))
    ax.set_xlim(0, 148); ax.set_ylim(0, 90); ax.set_aspect("equal"); ax.axis("off")
    lw = 1.0

    def w(*pts, **k):
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=K, lw=k.get("lw", lw), ls=k.get("ls", "-"), zorder=2, solid_joinstyle="miter")

    def lab(x, y, t, ha="center", va="center", fs=9, **k):
        ax.text(x, y, t, ha=ha, va=va, fontsize=fs, zorder=6, **k)

    def dot(x, y):
        ax.plot([x], [y], "o", ms=3, color=K, zorder=6)

    def res(x, y, L=9, H=3.2):
        ax.add_patch(Rectangle((x, y - H / 2), L, H, fc="white", ec=K, lw=lw, zorder=3))

    def ind(x, y, L=12, n=4):
        import numpy as np
        t = np.linspace(0, np.pi, 40); r = L / n / 2
        for i in range(n):
            ax.plot(x + r * (2 * i + 1) - r * np.cos(t), y + 1.25 * r * np.sin(t), color=K, lw=lw, zorder=3)

    def cap(x, y, W=8, gap=1.7):
        ax.add_patch(Rectangle((x - W / 2, y - gap / 2), W, gap, fc="white", ec="white", zorder=3))
        for s in (-1, 1):
            ax.plot([x - W / 2, x + W / 2], [y + s * gap / 2] * 2, color=K, lw=1.6, zorder=4)

    def batt(x, y):
        ax.add_patch(Rectangle((x - 4, y - 2.4), 8, 4.8, fc="white", ec="white", zorder=3))
        for dy, W in ((2.4, 8), (0.8, 4), (-0.8, 8), (-2.4, 4)):
            ax.plot([x - W / 2, x + W / 2], [y + dy] * 2, color=K, lw=1.5, zorder=4)

    def sw(x, y, name, side="left"):
        """IGBT-like switch with antiparallel diode, vertical, centre (x, y), half height 6."""
        w((x, y + 7), (x, y + 3.2), (x - 2.6, y + 1.6)); w((x - 2.6, y - 1.6), (x, y - 3.2), (x, y - 7))
        ax.plot([x - 2.6] * 2, [y - 2.8, y + 2.8], color=K, lw=1.6, zorder=3)
        ax.plot([x - 3.6] * 2, [y - 2.3, y + 2.3], color=K, lw=1.1, zorder=3); w((x - 3.6, y), (x - 6, y))
        ax.annotate("", xy=(x, y - 3.2), xytext=(x - 2.6, y - 1.6), arrowprops=dict(arrowstyle="-|>,head_width=0.11,head_length=0.2", lw=0.8, color=K, shrinkA=0, shrinkB=0))
        dx = x + 4.2
        w((x, y + 5), (dx, y + 5), (dx, y + 1.6)); w((dx, y - 1.6), (dx, y - 5), (x, y - 5))
        ax.add_patch(Polygon([(dx - 1.7, y - 1.6), (dx + 1.7, y - 1.6), (dx, y + 1.6)], fc="white", ec=K, lw=lw, zorder=3))
        ax.plot([dx - 1.7, dx + 1.7], [y + 1.6] * 2, color=K, lw=1.2, zorder=4)
        lab(x - 7, y, name, ha="right", fs=8.5)

    def iarrow(x0, x1, y, t):
        ax.annotate("", xy=(x1, y), xytext=(x0, y), zorder=6, arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.36", lw=0.9, color=K, shrinkA=0, shrinkB=0))
        lab((x0 + x1) / 2, y + 2.6, t)

    def leg(y0, src, rname, vname, iname, Lname, rL, S1, S2, title):
        top, mid = y0 + 34, y0 + 17
        # source + internal resistance
        w((8, y0), (8, mid), (12, mid)); w((21, mid), (45, mid)); w((54, mid), (78, mid))
        (batt if src == "b" else cap)(8, y0 + 8.5)
        lab(13.2, y0 + 8.5, "OCV(SOC$_b$)" if src == "b" else "$C_{sc},\\ v_C$", ha="left", fs=8.0)
        lab(5.6 if src == "b" else 5.2, y0 + 12.4, "+", fs=8)
        res(12, mid); lab(16.5, mid + 4.2, rname)
        # terminal voltage
        dot(31, mid); dot(31, y0); lab(35, y0 + 8.5, vname, fs=9)
        ax.annotate("", xy=(31, mid - 1.4), xytext=(31, y0 + 1.4), arrowprops=dict(arrowstyle="-|>,head_width=0.15,head_length=0.3", lw=0.8, color="0.25", shrinkA=0, shrinkB=0))
        iarrow(34, 42, mid + 2.2, iname)
        res(45, mid); lab(49.5, mid + 4.2, rL)
        ax.add_patch(Rectangle((58, mid - 0.8), 12, 1.6, fc="white", ec="white", zorder=2.5)); ind(58, mid); lab(64, mid + 5, Lname)
        # half bridge
        dot(78, mid); w((78, top), (78, mid + 15.5)); sw(78, mid + 8.5, S1); w((78, mid + 1.5), (78, mid - 1.5)); sw(78, mid - 8.5, S2); w((78, mid - 15.5), (78, y0))
        w((8, y0), (94, y0)); w((78, top), (100, top))
        ax.add_patch(Rectangle((2, y0 - 2.6), 87, 39.4, fc="none", ec="0.45", lw=0.7, ls="--", zorder=1))
        lab(3.4, y0 + 32.0, title, ha="left", fs=8.2, style="italic", linespacing=1.25)
    dot(78, 48); dot(78, 5)
    leg(48, "b", "$R_0$", "$v_b$", "$i_b$", "$L_b$", "$r_b$", "$S_{b1}$", "$S_{b2}$", "Battery and bidirectional\nboost converter (duty $d_b$ of $S_{b2}$)")
    leg(5, "sc", "$R_{esr}$", "$v_{sc}$", "$i_{sc}$", "$L_{sc}$", "$r_{sc}$", "$S_{s1}$", "$S_{s2}$", "Supercapacitor and bidirectional\nboost converter (duty $d_{sc}$ of $S_{s2}$)")
    # DC bus: positive rail x=100, negative rail x=94
    P, N = 100, 94
    w((P, 82), (P, 39)); dot(P, 82); dot(P, 39)
    # negative rail kept left of the positive one, with a gap where the SC top wire crosses
    w((N, 48), (N, 40.4)); w((N, 37.6), (N, 5)); dot(N, 48); dot(N, 5)
    # bus out
    w((P, 82), (138, 82)); w((94, 5), (138, 5))
    dot(112, 82); dot(112, 5); w((112, 82), (112, 5)); cap(112, 43.5); lab(118, 43.5, "$C_{dc}$", ha="left")
    ax.annotate("", xy=(126.5, 79), xytext=(126.5, 8), arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.36", lw=0.8, color="0.25", shrinkA=0, shrinkB=0))
    lab(125.2, 60, "$v_{dc}$", ha="right")
    w((138, 82), (138, 53)); w((138, 34), (138, 5))
    ax.add_patch(Rectangle((130.5, 34), 15, 19, fc="0.93", ec=K, lw=lw, zorder=3)); lab(138, 43.5, "Constant-\npower load\n$P_L(t)$", fs=7.8)
    ax.annotate("", xy=(138, 60), xytext=(138, 70), arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.36", lw=0.9, color=K, shrinkA=0, shrinkB=0))
    lab(136.8, 65.5, r"$\dfrac{P_L}{v_{dc}}$", ha="right", fs=9)
    save(fig, "fig2_circuit")


if __name__ == "__main__":
    fig1(); fig2()
