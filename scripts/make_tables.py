#!/usr/bin/env python3
"""Rebuild the result tables of the paper (Tables 3-10, A2, A3) from the shipped result files. No simulation is run.

    python scripts/make_tables.py            writes results/tables/table_<n>.md and prints them
    python scripts/make_tables.py 5 10       only the named tables

Every number is computed here from data/processed/, outer_loop_study/results/ or new_cycles/results/; none is typed.
Table 1 (literature) and Table 2 (parameters, see configs/nominal.yaml) are not results. Table A1: scripts/noise_floor.py.
"""
import json, os, re, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P, Q, N, OUT = (os.path.join(ROOT, *p) for p in (("data", "processed"), ("outer_loop_study", "results"), ("new_cycles", "results"), ("results", "tables")))
SD, LAMS = (101, 102, 103), (100.0, 250.0, 800.0)
PROP, SUBM = "DOB-AG, proposed (phi0 = 1.75 V)", "A-DO-SMC, scaled layer (submitted)"
ITEMS = [("us06", 1.0, "US06"), ("us06", 1.1, "US06×1.1"), ("wltc_high_3b", 1.0, "WLTC high"), ("wltc_extrahigh_3", 1.0, "WLTC extra-high"), ("wltc_extrahigh_3", 1.2, "WLTC extra-high×1.2")]
XTRA = [("wmtc_all", 1.0), ("ftpmc1b", 1.0), ("longHaulDriveCycle", 1.0)]


def js(*p): return json.load(open(os.path.join(*p), encoding="utf-8"))
def jl(*p): return [json.loads(x) for x in open(os.path.join(*p), encoding="utf-8")]
def key(d): return json.dumps(d, sort_keys=True)
def mean(rows, k): return float(np.mean([r[k] for r in rows]))


def write(n, caption, head, rows, left=1):
    t = f"**Table {n}.** {caption}\n\n" + "\n".join("| " + " | ".join(r) + " |" for r in [head, ["---"] * left + ["---:"] * (len(head) - left)] + rows) + "\n"
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, f"table_{n}.md"), "w", encoding="utf-8").write(t); print(t)


def tier1_runs():
    """Proposed law (fixed layer 1.75 V), every item, observer gain and noise seed."""
    return {(r["item"], r["scale"], r["lam"], r["seed"], r["noise"]): r for r in jl(P, "r1_tang1_chot_chot.jsonl")}


def table3():
    B, D = js(P, "r1_tier1_baselines.json"), tier1_runs(); R = B["results"]; rows = []
    names = [("PI", "PI"), ("DOB-PI", "DOB-PI"), ("DO-SMC low", "DO-SMC, 120 V/s"), ("DO-SMC high", f"DO-SMC, {B['ks_hi']:.0f} V/s"),
             ("DO-SMC wide", f"DO-SMC, {B['ks_wide']:.0f} V/s"), ("MPC", "Robust MPC"), ("A-DO-SMC", SUBM), (None, PROP)]
    for k, label in names:
        def q(sc, l): return [D["us06", sc, l, s, True] for s in SD] if k is None else [R[k][f"us06x{sc}"][f"{l:.0f}"][str(s)] for s in SD]
        rows.append([label] + [f"{mean(q(sc, l), m):.{d}f}" for sc, m, d in ((1.0, "max_dev_V", 2), (1.0, "rms_e_V", 3), (1.1, "max_dev_V", 2)) for l in LAMS])
    write("3", "Voltage control results on US06 for different λ (mean of noise seeds 101-103).",
          ["Outer loop"] + [f"{h}, λ={l:.0f}" for h in ("US06, max abs(e) (V)", "US06, RMS e (V)", "US06×1.1, max abs(e) (V)") for l in LAMS], rows)


def table4():
    D, A, T, KS = tier1_runs(), js(P, "asmc_compare.json")["results"], js(P, "r1_tradeoff.json")["runs"], js(P, "ks_max_proposed_us06.json")
    asmc = {"DO-ASMC, tuned": ("asmc", dict(as_eps=.25, as_gam=1e3, phi0=.5)), "DO-ASMC, bounded": ("asmck", dict(as_eps=.25, as_gam=1e4, phi0=.5, as_kmax=1200., as_taus=.002))}

    def full(ov, l):
        d = {r["job"]["seed"]: r["res"] for r in T if not r["job"].get("win") and r["job"]["ctrl"] == 4 and r["job"]["ov"] == ov and r["job"]["item"] == "us06"
             and r["job"]["scale"] == 1.0 and float(r["job"]["lam"]) == l and r["job"]["seed"] in SD}
        assert len(d) == 3; return list(d.values())
    rows = []
    for l in LAMS:
        a = A[f"lam{l:.0f}"]
        old = lambda k: [a[k]["us06x1.0"][str(s)] for s in SD]
        kold = lambda k: a[k]["us06x1.0"]["101"]["ks_max"]
        S = [(SUBM, old("a"), "du_rms_A", kold("a")), (PROP, [D["us06", 1.0, l, s, True] for s in SD], "rms_du_A", KS[f"{l:.0f}|20"]), ("DOB-AG, fixed 0.5 V layer", old("afix"), "du_rms_A", kold("afix"))]
        S += [(n, full(ov, l), "rms_du_A", kold(k)) for n, (k, ov) in asmc.items()]
        for n, q, du, ks in S:
            rows.append([f"{l:.0f}", n, f"{mean(q, 'max_dev_V'):.2f}", f"{mean(q, 'rms_e_V'):.3f}", f"{mean(q, du):.3f}", f"{100 * mean(q, 'sat_frac'):.2f}", f"{ks:.0f}" if ks < 1e5 else f"{ks:.1e}"])
    write("4", "Comparison of DOB-AG, A-DO-SMC and DO-ASMC on US06 (mean of seeds 101-103; k_s,max: seed 101, t > 0.2 s, 1 ms log).",
          ["λ (1/s)", "Tier 1", "max abs(e) (V)", "RMS e (V)", "RMS Δu (A)", "Saturation (%)", "k_s,max (V/s)"], rows, 2)


def table5():
    M = js(Q, "lock.json"); X = {r["k"]: r["r"] for r in jl(Q, "x9_test.jsonl")}
    q = lambda n, i, s: [X[key({"ctrl": M[n][0], "item": i, "scale": s, "lam": M[n][2], "seed": x, "ov": M[n][1]})] for x in SD]
    kp = lambda n: f"k' = {M[n][1]['ks'] / M[n][1]['phi']:.0f} 1/s"; a, d, w = M["DO-ASMC"][1], M["DO-SMC"][1], M["NEW"]
    L = [("FL-NDO1", PROP, f"phi0 = {M['FL-NDO1'][1]['phi0']} V"), ("SUBMITTED", SUBM, "k' = 240 1/s"), ("DOB-PI", "DOB-PI", kp("DOB-PI")), ("DOB-PI+NDO2", "DOB-PI, second-order observer", kp("DOB-PI+NDO2")),
         ("DO-SMC", "Fixed-gain DO-SMC", f"{d['ks']:.0f} V/s; boundary layer {d['phi']:.0f} V"), ("DO-ASMC", "DO-ASMC", f"eps_s = {a['as_eps']:g} V; gamma = {a['as_gam']:.0f} 1/s²; phi0 = {a['phi0']:g} V"),
         ("MPC", "Robust MPC", kp("MPC")), ("NEW", "Adaptive-λ variant", f"phi0 = {w[1]['phi0']:g} V; λ from {w[2]:.0f} to {w[1]['lmax']:.0f} 1/s")]
    rows = []
    for n, label, par in L:
        c = [q(n, i, s) for i, s, _ in ITEMS]
        rows.append([label, par, f"{M[n][2]:.0f}"] + [f"{mean(v, 'max_dev_V'):.3f} ({max(r['max_dev_V'] for r in v):.3f})" for v in c] + [f"{mean(c[0], 'rms_du_A'):.3f}"])
    write("5", "Comparison of outer loops at the same RMS Δu budget: max abs(e) (V), mean of three noise seeds (worst value).",
          ["Outer loop", "Parameters", "λ (1/s)"] + [z[2] for z in ITEMS] + ["RMS Δu (A), US06"], rows, 2)


class Supervisors:
    AG, A3 = tuple(range(11, 111, 11)), (11, 22, 33)
    BASE = [("Fixed θ", "fixed"), ("SOC rule", "rule"), ("MPC-EMS, held load", "MPC-EMS (persistence)"), ("MPC-EMS, load preview", "MPC-EMS (preview)")]
    NF, TD, RT = "TD3, no filter", "TD3 + filter", "TD3 + filter + RTA"

    def __init__(self):
        self.E, self.M = js(P, "eval_results.json")["results"], js(P, "r1_rta_design.json")["selected_margin"]
        self.L = {(r["agent"], r["margin"], r["item"], r["scale"], r["seed"]): r for r in js(P, "r1_eval_locked.json")["runs"]}
        self.names = [g for g, _ in self.BASE] + [self.NF, self.TD, self.RT]

    def runs(self, g, item, sc, extra=False):
        """One list per agent, one entry per noise seed."""
        k = f"{'xtra:' if extra else ''}{item}x{sc}"; sd = (101,) if extra else SD
        if g in (self.TD, self.RT): return [[self.L[a, None if g == self.TD else self.M, item, sc, s] for s in sd] for a in self.AG]
        if g == self.NF: return [] if extra else [[self.E[f"A-DO-SMC + TD3 no-filter [s{a}]"][k][str(s)] for s in sd] for a in self.A3]
        return [[self.E["A-DO-SMC + " + dict(self.BASE)[g]][k][str(s)] for s in sd]]


def level(r):
    """3 = stopped, 2 = power shortfall (saturated samples), 1 = abs(e) above 5 V, 0 = none."""
    return 3 if r["status"] != "ok" else 2 if r["sat_frac"] > 0 else 1 if r["max_dev_V"] > 5 else 0


T6_ITEMS = [ITEMS[0], ITEMS[2], ITEMS[3], ITEMS[4], ITEMS[1]]


def table6():
    S = Supervisors()
    def cell(g, i, s):
        v = np.array([mean(q, "ib_rms_A") for q in S.runs(g, i, s)]); return f"{v.mean():.1f}" + (f" ± {v.std(ddof=1):.1f}" if len(v) > 1 else "")
    write("6", "RMS battery current of the supervisors (A); TD3: mean ± standard deviation over agents.", ["Supervisor"] + [z[2] for z in T6_ITEMS], [[g] + [cell(g, i, s) for i, s, _ in T6_ITEMS] for g in S.names])


def table7():
    S = Supervisors()
    def cnt(g, I, x):
        c = [level(r) for i in I for q in S.runs(g, i[0], i[1], x) for r in q]
        return f"{c.count(1)} / {c.count(2)} / {c.count(3)} ({len(c)})" if c else "–"
    write("7", "Number of runs by degradation level 1 / 2 / 3 (total).", ["Supervisor", "Five test cases", "Three cycles added later"], [[g, cnt(g, ITEMS, False), cnt(g, XTRA, True)] for g in S.names])


def table8():
    S = Supervisors(); rows = []
    rg = lambda a, p: p % min(a) if p % min(a) == p % max(a) else p % min(a) + "–" + p % max(a)
    for i, s, l in T6_ITEMS:
        for g in S.names:
            q = [r for z in S.runs(g, i, s) for r in z]; d = [r for r in q if r["sat_frac"] > 0]
            if d: rows.append([l, g, f"{len(d)}/{len(q)}", rg([100 * r["sat_frac"] for r in d], "%.2f"), rg([r["max_dev_V"] for r in d], "%.1f"), rg([r["vsc_min_V"] for r in d], "%.1f"), f"{sum(level(r) == 3 for r in q)}/{len(q)}"])
    write("8", "Combinations with a power shortfall.", ["Cycle", "Supervisor", "Runs with a shortfall", "Saturated samples (%)", "max abs(e) (V)", "min v_C (V)", "Stopped runs"], rows, 2)


def table9():
    rows = []
    for label, o in js(P, "bus_sag_events_us06x1.1.json").items():
        E, s = o["events"], o["summary"]; b = min(E, key=lambda e: e["vdc_min"]); t = b["t_to_clamp_s"]
        rows.append([label, f"{100 * s['sat_frac']:.2f}", f"{sum(e['dur_s'] for e in E):.2f}", str(len(E)), f"{b['PL_max_kW']:.0f}", f"{b['vC_start']:.0f}", "–" if t is None else f"{1e3 * t:.0f}", f"{b['vdc_min']:.0f}", f"{b['vb_at_min']:.0f}", f"{b['ib_max']:.0f}"])
    write("9", "Evolution of the voltage sags on US06×1.1, noise seed 101 (from 'Peak P_L' onward: the deepest event).",
          ["Supervisor", "Saturated samples (%)", "Total time with abs(e) > 5 V (s)", "Number of events", "Peak P_L (kW)", "v_C at onset (V)", "Time until v_dc <= v_b (ms)", "min v_dc (V)", "v_b at that point (V)", "Peak i_b (A)"], rows)


def table10():
    rd = lambda p: {tuple(x["j"]): x["r"] for x in jl(N, p + ".jsonl")}
    T1, T2, C, AG = rd("t1"), rd("t2"), ("la92", "sc03", "nycc"), range(11, 111, 11)
    ix = np.random.default_rng(0).integers(0, 10, (10000, 10))
    e = lambda n, c: np.array([T1[n, 0, 0, c, 1.0, d]["max_dev_V"] for d in SD])
    m = lambda k, a, r, c: np.mean([T2[k, a, r, c, 1.0, d]["ib_rms_A"] for d in SD])
    ag = lambda r, c: np.array([m("filterv2", a, r, c) for a in AG])
    bad = lambda r, c: sum(T2["filterv2", a, r, c, 1.0, d]["status"] != "ok" or T2["filterv2", a, r, c, 1.0, d]["sat_frac"] > 0 for a in AG for d in SD)

    def rel(r, c, k):
        v, x = ag(r, c), m(k, 0, 0, c); lo, hi = np.percentile(100 * (v[ix].mean(1) / x - 1), [2.5, 97.5])
        return f"{100 * (v.mean() / x - 1):+.1f} % [{lo:+.1f}; {hi:+.1f}]".replace("-", "−")
    rows = [[f"max abs(e) (V), {l}"] + [f"{e(n, c).mean():.3f} ({e(n, c).max():.3f})" for c in C] for n, l in (("FL-NDO1", "DOB-AG, proposed"), ("DOB-PI", "DOB-PI"), ("DOB-PI+NDO2", "DOB-PI, second-order observer"))]
    rows += [[f"RMS battery current (A), {l}"] + [f"{m(k, 0, 0, c):.2f}" for c in C] for k, l in (("fixed", "fixed parameters"), ("rule", "SOC rule"), ("mpcp", "MPC-EMS, held load"))]
    for r, l in ((0, "TD3 + filter"), (1, "TD3 + filter + switch")):
        rows.append([f"RMS battery current (A), {l}"] + [f"{ag(r, c).mean():.2f} ± {ag(r, c).std(ddof=1):.2f}" for c in C])
        rows += [[f"{l} vs. {x}"] + [rel(r, c, k) for c in C] for k, x in (("fixed", "fixed parameters"), ("rule", "SOC rule"), ("mpcp", "MPC-EMS"))]
    rows.append(["Failed runs, TD3 + filter: without / with the switch"] + [f"{bad(0, c)}/30; {bad(1, c)}/30" for c in C])
    write("10", "Three cycles run once after the design freeze, load ×1.0. TD3: mean ± standard deviation over ten agents, 95 % bootstrap intervals over agents.", ["Metric", "LA92", "SC03", "NYCC"], rows)


def tableA2():
    te = {(i, s) for i, s, _ in ITEMS}; rows = []
    for nm, f, LL in (("proposed", "r1_tang1_chot_chot.jsonl", (100., 150., 250., 800.)), ("submitted", "r1_tang1_chot_luat_cu.jsonl", LAMS)):
        S = jl(P, f)
        for l in LL:
            for nz in (False, True):
                q = [r for r in S if r["lam"] == l and r["noise"] == nz and (r["item"], r["scale"]) in te]
                rows.append([nm, f"{l:.0f}", "yes" if nz else "no", str(len(q)), str(sum(r["viol"] > 0 for r in q)), f"{sum(r['viol'] for r in q):,} / {sum(r['n'] for r in q):,}",
                             f"{max(r['dstar'] for r in q):.0f}", f"{min(r['rmin'] for r in q):.3f}", f"{sum(r['outside_layer_n'] for r in q):.0f}"])
    write("A2", "Direct check of Assumption 1 on the five test cases, every 50 μs sample, t > 0.2 s.",
          ["Law", "λ (1/s)", "Measurement noise", "Number of runs", "Runs with violations", "Violating samples / total samples", "Largest δ* (V/s)", "Smallest r_min", "Samples outside the boundary layer"], rows, 3)


def tableA3():
    R = jl(P, "r1_bien_nhieu_chot.jsonl"); rows = []
    for l in (100., 150., 250., 800.):
        for z in (False, True):
            q = [r for r in R if r["lam"] == l and r["noise"] == z]; m = lambda k: max(r[k] for r in q)
            for r in q: assert r["sat"] == 0 and r["cond_step"] <= 1 and r["cond_a"] <= 1 and r["s_max"] <= r["phi0"] + r["n_max"] + r["Omega"] and r["e_max"] <= r["bound_e"]
            rows.append([f"{l:.0f}", "yes" if z else "no", str(len(q)), f"{sum(r['viol'] for r in q):,.0f}", f"{m('Omega'):.4f}", f"{m('n_max'):.2f}", f"{m('s_max'):.2f}",
                         f"{max(r['phi0'] + r['n_max'] + r['Omega'] for r in q):.2f}", f"{m('e_max'):.2f}", f"{m('bound_e'):.2f}"])
    write("A3", "Check of Proposition A1 at every 50 μs sample.",
          ["λ (1/s)", "Measurement noise", "Number of runs", "Samples with abs(D~) >= k_s", "Largest Ω (V)", "n_bar (V)", "Largest abs(s~) (V)", "Bound on abs(s~) (V)", "max abs(e) (V)", "Bound on abs(e) (V)"], rows, 2)


TABLES = {"3": table3, "4": table4, "5": table5, "6": table6, "7": table7, "8": table8, "9": table9, "10": table10, "A2": tableA2, "A3": tableA3}

if __name__ == "__main__":
    for n in sys.argv[1:] or TABLES: TABLES[n]()
