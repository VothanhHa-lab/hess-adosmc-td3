#!/usr/bin/env python3
"""Rebuild Tables S1-S32 of the supplementary material from the shipped result files. No simulation is run.

    python scripts/make_supplement_tables.py            writes results/tables/table_S<n>.md and prints them
    python scripts/make_supplement_tables.py S5 S19     only the named tables

Every result is computed here from a stored file; none is typed. Tables S7 and S13 use small files derived from logs that are too
large to ship: see scripts/resistive_losses.py and simulink/tools/collect_windows.py.
"""
import csv, json, os, sys
import numpy as np, yaml
from scipy.stats import t as student

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from make_tables import ROOT, P, Q, N, SD, LAMS, PROP, SUBM, ITEMS, js, jl, key, mean, tier1_runs, write  # noqa: E402

SIM = os.path.join(ROOT, "simulink", "results"); AG = (11, 22, 33, 44, 55, 66, 77, 88, 99, 110)
ITEM3 = [("wmtc_all", 1.0, "WMTC"), ("ftpmc1b", 1.0, "FTP-MC1b"), ("longHaulDriveCycle", 1.0, "Long-haul")]
E, U, DU, IB, VC = "max abs(e) (V)", "RMS e (V)", "RMS Δu (A)", "RMS i_b (A)", "min v_C (V)"
SEC = "DOB-PI, second-order observer"


def rd(*p): return list(csv.DictReader(x for x in open(os.path.join(*p), encoding="utf-8") if x[0] != "#"))
def cfg(*p): return yaml.safe_load(open(os.path.join(ROOT, *p), encoding="utf-8"))
def by_lam(*heads): return [f"{h}, λ={l:.0f}" for h in heads for l in LAMS]
def by_item(h, items=ITEMS): return [f"{h}, {z[2]}" for z in items]
def level(r): return 3 if r["status"] != "ok" else 2 if r["sat_frac"] > 0 else 1 if r["max_dev_V"] > 5 else 0
def big(x): return f"{x:.0f}" if x < 1e5 else f"{x:.1e}"


# ---------------------------------------------------------------- voltage loop
BASE = [("PI", "PI"), ("DOB-PI", "DOB-PI"), ("DO-SMC low", "DO-SMC, 120 V/s"), ("DO-SMC high", "DO-SMC, 1200 V/s"), ("DO-SMC wide", "DO-SMC, 2600 V/s"), ("MPC", "Robust MPC"), ("A-DO-SMC", SUBM)]


def baselines():
    B = js(P, "r1_tier1_baselines.json"); assert B["ks_hi"] == 1200 and round(B["ks_wide"]) == 2600; return B["results"]


def tableS1():
    B, T = baselines(), js(P, "timing_two_tier.json"); rows = []
    for k, lab, tm in (("PI", "PI (same small-signal poles)", "PI"), ("DO-SMC low", "DO-SMC, low gain (120 V/s)", "DO-SMC (paper)"), ("DO-SMC high", "DO-SMC, high gain (1200 V/s)", "DO-SMC (paper)"),
                       ("MPC", "Robust MPC (offset-free, N = 20)", "Robust MPC"), ("A-DO-SMC", SUBM, "A-DO-SMC")):
        rows.append([lab] + [f"{mean(B[k][i]['250'].values(), m):.{d}f}" for i in ("us06x1.0", "us06x1.1", "wltc_extrahigh_3x1.2") for m, d in (("max_dev_V", 2), ("rms_e_V", 3))] + [f"{T[tm + ' (tier-1 update, us)']:.2f}"])
    write("S1", "Voltage loop in the submitted version (λ = 250 1/s, mean of seeds 101-103).", ["Outer loop"] + [f"{i}: {m}" for i in ("US06", "US06×1.1", "WLTC extra-high×1.2") for m in (E, U)] + ["Update time (μs)"], rows)


def tableS2():
    B, D, rows = baselines(), tier1_runs(), []
    for i, s, lab in ITEMS:
        for l in LAMS:
            for k, n in BASE + [(None, PROP)]:
                q = [D[i, s, l, x, True] for x in SD] if k is None else list(B[k][f"{i}x{s}"][f"{l:.0f}"].values())
                out = "–" if k in ("PI", "DOB-PI", "MPC") else f"{sum(r['outside_layer_n'] for r in q):,.0f}"
                rows.append([lab, f"{l:.0f}", n, f"{mean(q, 'max_dev_V'):.2f}", f"{mean(q, 'rms_e_V'):.3f}", f"{100 * mean(q, 'sat_frac'):.2f}", out])
    write("S2", "Results of the eight outer loops for each λ.", ["Cycle", "λ (1/s)", "Outer loop", E, U, "Saturation (%)", "Samples outside the boundary layer (3 runs)"], rows, 3)


def tableS3():
    B, D, rows = baselines(), tier1_runs(), []
    for k, n in BASE + [(None, PROP)]:
        if k == "DOB-PI": continue
        pairs = [(D[i, s, l, x, True] if k is None else B[k][f"{i}x{s}"][f"{l:.0f}"][str(x)], B["DOB-PI"][f"{i}x{s}"][f"{l:.0f}"][str(x)]) for i, s, _ in ITEMS for l in LAMS for x in SD]
        rows.append([n, str(len(pairs))] + [f"{max(abs(a[m] - b[m]) for a, b in pairs):.2g}" for m in ("max_dev_V", "rms_e_V")] + ["–" if k in ("PI", "MPC") else f"{sum(a['outside_layer_n'] for a, _ in pairs):,.0f}", f"{100 * max(a['sat_frac'] for a, _ in pairs):.2f}"])
    write("S3", "Paired differences from DOB-PI (same cycle, λ and noise seed).", ["Compared with DOB-PI", "Number of run pairs", f"Largest difference in {E}", f"Largest difference in {U}", "Total samples outside the boundary layer", "Largest saturation (%)"], rows)


def replay():
    """Laws under the recorded schedules of the three agents of release V1.0 (scripts/agent_schedule_replay.py)."""
    R = {tuple(x["j"]): x["r"] for x in jl(P, "agent_schedule_replay.jsonl")}
    return lambda a, law, sc: {d: R["phat_lai", a, law, sc, d] for d in SD}


def tableS4():
    A, D, KS = js(P, "asmc_compare.json")["results"], tier1_runs(), js(P, "ks_max_proposed_us06.json"); T = js(P, "r1_tradeoff.json")["runs"]
    init = dict(as_eps=.25, as_gam=1e4, phi0=.5); OV = {"asmc0": init, "asmc": {**init, "as_gam": 1e3}, "asmck": {**init, "as_kmax": 1200., "as_taus": .002}}

    def rerun(k, l, sc):
        d = {r["job"]["seed"]: r["res"] for r in T if not r["job"].get("win") and r["job"]["ctrl"] == 4 and r["job"]["ov"] == OV[k] and r["job"]["item"] == "us06" and r["job"]["scale"] == sc and float(r["job"]["lam"]) == l and r["job"]["seed"] in SD}
        assert len(d) == 3; return list(d.values())
    rows, G, LAW = [], replay(), {"a": "cu", "afix": "lop05", "asmc": "chinh", "asmck": "chan", "asmc0": "dau"}
    for c in ("lam100", "lam250", "lam800", "agent11", "agent22", "agent33"):
        const = c.startswith("lam"); l = float(c[3:]) if const else None
        for k, n in (("a", SUBM), (None, PROP), ("afix", "DOB-AG, fixed 0.5 V layer"), ("asmc", "DO-ASMC, tuned"), ("asmck", "DO-ASMC, bounded"), ("asmc0", "DO-ASMC, initial")):
            if k is None and not const: continue
            if k is None: q, q1, du, ks = [D["us06", 1.0, l, x, True] for x in SD], [D["us06", 1.1, l, x, True] for x in SD], "rms_du_A", KS[f"{l:.0f}|20"]
            elif not const: g = G(int(c[5:]), LAW[k], 1.0); q, q1, du, ks = list(g.values()), list(G(int(c[5:]), LAW[k], 1.1).values()), "rms_du_A", g[101]["ks_max"]
            else:
                q, q1, du, ks = list(A[c][k]["us06x1.0"].values()), list(A[c][k]["us06x1.1"].values()), "du_rms_A", A[c][k]["us06x1.0"]["101"]["ks_max"]
                if k in OV: q, q1, du = rerun(k, l, 1.0), rerun(k, l, 1.1), "rms_du_A"
            rows.append([f"λ = {l:.0f}" if const else f"agent {c[5:]}", n, f"{mean(q, 'max_dev_V'):.2f}", f"{mean(q, 'rms_e_V'):.3f}", f"{mean(q, du):.3f}", f"{100 * mean(q, 'sat_frac'):.2f}", big(ks), f"{mean(q1, 'max_dev_V'):.2f}"])
    write("S4", "DOB-AG, A-DO-SMC and DO-ASMC, full comparison on US06.", ["λ schedule", "Tier 1", E, U, DU, "Saturation (%)", "k_s,max (V/s)", f"US06×1.1: {E}"], rows, 2)


# ---------------------------------------------------------------- supervisors
class Sup:
    NAMES = [("fixed", "Fixed parameters"), ("rule", "SOC rule"), ("MPC-EMS (persistence)", "MPC-EMS, held load"), ("MPC-EMS (preview)", "MPC-EMS, load preview†"), ("nofilter", "TD3, no filter"), ("td3", "TD3 + filter"), ("rta", "TD3 + filter + RTA")]

    def __init__(self):
        self.E = js(P, "eval_results.json")["results"]; self.M = js(P, "r1_rta_design.json")["selected_margin"]
        self.L = {(r["agent"], r["margin"], r["item"], r["scale"], r["seed"]): r for r in js(P, "r1_eval_locked.json")["runs"]}

    def runs(self, g, i, s):
        """one list of runs (over noise seeds) per agent"""
        x = i in {z[0] for z in ITEM3}; k = f"{'xtra:' if x else ''}{i}x{s}"; sd = (101,) if x else SD
        if g in ("td3", "rta"): return [[self.L[a, self.M if g == "rta" else None, i, s, d] for d in sd] for a in AG]
        if g == "nofilter": return [] if x else [[self.E[f"A-DO-SMC + TD3 no-filter [s{a}]"][k][str(d)] for d in sd] for a in AG[:3]]
        return [[self.E["A-DO-SMC + " + g][k][str(d)] for d in sd]]

    def agents(self, g, i, s, m): return np.array([mean(q, m) for q in self.runs(g, i, s)])

    def full(self, items):
        def f(v, d, c=1.0): return f"{c * v.mean():.{d}f}" + (f" ± {c * v.std(ddof=1):.{d}f}" if len(v) > 1 else "")
        return [[lab, n] + [f(self.agents(g, i, s, m), d, c) for m, d, c in (("max_dev_V", 2, 1), ("ib_rms_A", 1, 1), ("sat_frac", 2, 100), ("vsc_min_V", 0, 1))] + [str(sum(level(r) == 3 for q in self.runs(g, i, s) for r in q))]
                for i, s, lab in items for g, n in self.NAMES if self.runs(g, i, s)]


ORD = [ITEMS[0], ITEMS[2], ITEMS[3], ITEMS[4], ITEMS[1]]       # order of the supervisor tables


def tableS5(): write("S5", "Metrics of the supervisors (TD3: mean ± standard deviation over the agents).", ["Cycle", "Supervisor", E, IB, "Saturation (%)", VC, "Stopped runs"], Sup().full(ORD), 2)
def tableS6(): write("S6", "Results on the three added cycles (noise seed 101).", ["Cycle", "Supervisor", E, IB, "Saturation (%)", VC, "Stopped runs"], Sup().full(ITEM3), 2)


def tableS7():
    L, rows = js(P, "resistive_losses.json")["losses"], []; H = [("fixed",), ("rule",), ("MPC-EMS (persistence)",), tuple(f"TD3 + filter v2 [s{a}]" for a in AG[:3])]
    for k, lab in (("us06x1.0", "US06"), ("wltc_high_3bx1.0", "WLTC high"), ("wltc_extrahigh_3x1.0", "WLTC extra-high"), ("xtra:wmtc_allx1.0", "WMTC"), ("xtra:ftpmc1bx1.0", "FTP-MC1b")):
        v = [np.mean([[L[k][n]["battery_Wh"], L[k][n]["sc_Wh"]] for n in h], 0) for h in H]
        rows.append([lab] + [f"{b:.1f} / {s:.1f}" for b, s in v] + [f"{100 * (x.sum() / v[0].sum() - 1):+.1f}" for x in v[1:]])
    write("S7", "Resistive losses of the two source branches, battery / supercapacitor (noise seed 101; TD3: agents 11, 22, 33).", ["Cycle", "Fixed (Wh)", "SOC rule (Wh)", "MPC-EMS (Wh)", "TD3 (Wh)", "Total vs. fixed, SOC rule (%)", "MPC-EMS (%)", "TD3 (%)"], rows)


def tableS8():
    R, rows = js(ROOT, "archive_reduced_storage", "processed", "eval_results.json")["results"], []
    A = lambda f: ["A-DO-SMC + " + f.format(a) for a in AG[:3]]
    for i, s, lab in [ITEMS[0], ITEMS[1]] + ITEMS[2:] + ITEM3:
        k = f"{'xtra:' if (i, s, lab) in ITEM3 else ''}{i}x{s}"; m = lambda ns, q: np.mean([mean(R[n][k].values(), q) for n in ns]); bad = lambda n: [r["status"] != "ok" for r in R[n][k].values()]
        fx, td, nf = ["A-DO-SMC + fixed"], A("TD3 + filter v2 [s{}]"), [n for n in A("TD3 no-filter [s{}]") if k in R[n]]
        rows.append([lab, f"{100 * (m(td, 'ib_rms_A') / m(fx, 'ib_rms_A') - 1):+.1f}"] + [f"{100 * m(n, 'sat_frac'):.2f}" for n in (fx, td, ["A-DO-SMC + MPC-EMS (persistence)"])]
                    + [f"{sum(sum(bad(n)) for n in nf)}/{sum(len(bad(n)) for n in nf)}" if nf else "–", str(sum(bad("A-DO-SMC + MPC-EMS (preview)")))])
    write("S8", "Results on the plant with the small storage (configs/reduced_storage.yaml).", ["Cycle", "ΔRMS i_b, TD3 (%)", "Saturation, fixed (%)", "Saturation, TD3 (%)", "Saturation, MPC-EMS (%)", "Stopped runs, TD3, no filter", "Stopped runs, MPC-EMS, load preview"], rows)


def tableS9():
    D, G, rows = js(P, "lambda_robustness.json")["results"], replay(), []
    for a in AG[:3]:
        D[f"agent{a}"] = {t: {f"us06x{sc}": {str(d): {**r, "cond_minratio": r.get("rmin")} for d, r in G(a, w, sc).items()} for sc in (1.0, 1.1)} for t, w in (("hi", "hi"), ("a", "cu"))}
    for c in ("lam100", "lam250", "lam800", "agent11", "agent22", "agent33"):
        q = [D[c]["a"][i]["101"] for i in ("us06x1.0", "us06x1.1")]; lo, hi = min(x["lam_min"] for x in q), max(x["lam_max"] for x in q)
        r = [f"constant, {c[3:]}" if c[0] == "l" else f"agent {c[5:]}", f"{lo:.0f}" if hi - lo < 1 else f"{lo:.0f}–{hi:.0f}"]
        for i in ("us06x1.0", "us06x1.1"):
            for t in ("hi", "a"):
                v = D[c][t][i]; r += [f"{mean(v.values(), 'max_dev_V'):.2f}" + ("‡" if max(x["sat_frac"] for x in v.values()) > 0 else ""), f"{v['101']['cond_minratio']:.3f}"]
        rows.append(r)
    write("S9", "Fixed gain and A-DO-SMC under the λ schedules of the agents (r_min: seed 101, 1 ms log; ‡ power shortfall).", ["λ schedule", "Range of λ (1/s)"] + [f"{i}, {t}: {m}" for i in ("US06", "US06×1.1") for t in ("1200 V/s", "A-DO-SMC, scaled layer") for m in (E, "r_min")], rows, 2)


# ---------------------------------------------------------------- equal control-effort budget
BUD = (("DOB-PI", "DOB-PI"), ("A-DO-SMC", SUBM), ("MPC", "Robust MPC"), ("DO-ASMC", "DO-ASMC"), ("A-DO-GS", "Adaptive gain, no saturation"), ("A-DO-SMC-FL", "DOB-AG, fixed layer"))


def budget():
    d, R = js(P, "r1_tradeoff.json"), {}
    for r in d["runs"]:
        j = r["job"]
        if not j.get("win"): R[j["ctrl"], key(j["ov"]), j["item"], j["scale"], j["lam"], j["seed"]] = r["res"]
    return d["selected"], lambda s, i, sc, l, x: R[s["ctrl"], key(s["ov"]), i, sc, l, x]


def param(n, o):
    if n == "DO-ASMC": return f"eps_s = {o['as_eps']:g} V; gamma = {o['as_gam']:g} 1/s²; " + (f"phi0 = {o['phi0']:g} V" if o["phi0"] else "scaled layer")
    return f"phi0 = {o['phi0']:g} V" if "phi0" in o else f"k' = {o['ks'] / o['phi']:g} 1/s"


def budget_table(n, sc, lab):
    S, g = budget(); rows = []
    for b in ("low", "high"):
        for k, name in BUD:
            s = S[f"{k}|{b}"]; rows.append([b, name, param(k, s["ov"])] + [f"{f([g(s, 'us06', sc, l, x)[m] for x in SD]):.2f}" for m, f in (("max_dev_V", max), ("rms_du_A", np.mean)) for l in LAMS])
    write(n, f"Outer loops at the same RMS Δu budget, {lab} (max abs(e): worst of three seeds).", ["Budget", "Outer loop", "Parameters"] + by_lam(E, DU), rows, 3)


def tableS10(): budget_table("S10", 1.1, "US06×1.1")
def tableS17(): budget_table("S17", 1.0, "US06")


def tableS11():
    S, g = budget()
    write("S11", "Selected parameters on the three remaining training cycles (noise seed 101).", ["Budget", "Outer loop", "Cycle"] + by_lam(E),
          [[b, n, c] + [f"{g(S[f'{k}|{b}'], i, 1.0, l, 101)['max_dev_V']:.3f}" for l in LAMS] for b in ("low", "high") for k, n in BUD for i, c in (("udds", "UDDS"), ("hwfet", "HWFET"), ("TSDC_tripno_42648_cycle", "TSDC"))], 3)


def tableS12():
    B, C, rows = baselines(), js(P, "r1_dosmc_ci.json")["ci"], []
    for k, g in (("DO-SMC low", "120"), ("DO-SMC high", "1200"), ("DO-SMC wide", "2600")):
        for i, s, lab in ITEMS:
            for l, r in C.get(k, {}).get(f"{i}x{s}", {}).items():
                q = [B[k][f"{i}x{s}"][l].values(), r.values()]
                rows.append([g, lab, l] + [f"{mean(x, 'max_dev_V'):.2f}" for x in q] + [f"{mean(x, 'rms_e_V'):.3f}" for x in q] + [f"{sum(z['outside_layer_n'] for z in x):,.0f}" for x in q])
    write("S12", "DO-SMC before and after adding conditional integration.", ["Gain (V/s)", "Cycle", "λ (1/s)"] + [f"{m}, {a}" for m in (E, U, "Samples outside the layer") for a in ("as in Table 3", "conditional")], rows, 2)


# ---------------------------------------------------------------- Simulink
def tableS13():
    S = {(x["window"], int(x["controller_code"]), int(x["lambda_per_s"])): x for x in rd(SIM, "window_summary.csv")}; rows = []
    for w in ("W1", "W2", "N1"):
        for c, n in ((1, "PI"), (2, "DOB-PI"), (3, "DO-SMC, 120 V/s"), (5, "DO-SMC, 2600 V/s"), (4, SUBM), (10, "DOB-AG, proposed")):
            q = [S.get((w, c, int(l))) for l in LAMS]
            if None not in q: rows.append([w, n] + [f"{float(x[m]):.2f}" for m in ("max_dev_V", "rms_du_A") for x in q] + ["–" if c < 3 else " / ".join(f"{int(x['n_outside']):,}" for x in q)])
    write("S13", "Simulink results on the 3 s windows of US06 (60,000 samples each).", ["Window", "Outer loop"] + by_lam(E, DU) + ["Samples outside the layer, λ=100 / 250 / 800"], rows, 2)


def tableS14():
    M = {"base": "(8) with v_sc (proposed)", "prec_ir": "(8) with v_sc + R_esr i_sc", "esr_floor": "Lower bound (44) instead of (43)"}
    write("S14", "Effect of the voltage drop across R_esr (US06, noise seed 101).", ["Supervisor", "Load factor", "Variant", E, IB, VC, "Final v_C (V)", "Mean v_sc,ref (V)"],
          [[r["label"], str(r["scale"]), M[r["mode"]]] + [f"{r[m]:.{d}f}" for m, d in (("max_dev_V", 2), ("ib_rms_A", 2), ("vsc_min_V", 1), ("vsc_final_V", 1), ("vscref_mean_V", 1))] for r in js(P, "r1_vsc_chot.json")], 3)


def tableS15():
    B, D, rows = baselines()["DOB-PI"], tier1_runs(), []
    for i, s, lab in ITEMS[2:]:
        for n, f in (("DOB-PI", lambda l: list(B[f"{i}x{s}"][f"{l:.0f}"].values())), (PROP, lambda l: [D[i, s, l, x, True] for x in SD])):
            rows.append([lab, n] + [f"{max(r['max_dev_V'] for r in f(l)):.3f}" for l in LAMS] + [f"{mean(f(l), 'rms_e_V'):.4f}" for l in LAMS])
    write("S15", "DOB-AG and DOB-PI on the three WLTC cases.", ["Cycle", "Outer loop"] + by_lam(E + ", worst case", U), rows, 2)


LAWS = [("FL-NDO1", PROP), ("SUBMITTED", SUBM), ("DOB-PI", "DOB-PI"), ("DOB-PI+NDO2", SEC), ("DO-SMC", "DO-SMC, fixed gain"), ("DO-ASMC", "DO-ASMC"), ("MPC", "Robust MPC"), ("NEW", "Adaptive-λ variant")]


def tableS16():
    M, Z = js(Q, "lock.json"), {}
    for r in jl(Q, "x12_sach.jsonl"):
        j = json.loads(r["k"]); o = {k: v for k, v in j["ov"].items() if k not in ("sig_v", "sig_i")}
        for n in M:
            if M[n] == [j["ctrl"], o, j["lam"]]: Z[n, j["item"], j["scale"]] = r["r"]
    write("S16", "Outer loops without measurement noise.", ["Outer loop"] + by_item(E) + by_item(U, ITEMS[:3]), [[lab] + [f"{Z[n, i, s]['max_dev_V']:.3f}" for i, s, _ in ITEMS] + [f"{Z[n, i, s]['rms_e_V']:.4f}" for i, s, _ in ITEMS[:3]] for n, lab in LAWS])


def tableS18():
    M, Y = js(Q, "lock.json"), {r["k"]: r["r"] for r in jl(Q, "x6.jsonl")}
    V = [("Nominal", {}, 1.0), ("Load ×1.2", {}, 1.2), ("True C_dc −20 %", {"Cdc": 4.7e-3 * .8}, 1.0), ("True C_dc +20 %", {"Cdc": 4.7e-3 * 1.2}, 1.0), ("Voltage noise ×2", {"sig_v": .4}, 1.0), ("Current-loop bandwidth ×0.5", {"wci": 2513.}, 1.0), ("No noise", {"sig_v": 0., "sig_i": 0.}, 1.0)]
    y = lambda n, ov, s, x: Y[key({"ctrl": M[n][0], "item": "NREL13", "lam": M[n][2], "scale": s, "seed": x, "ov": {**M[n][1], **ov}, "win": {"t_start": 175.89, "duration": 54.0}})]
    L = (("FL-NDO1", PROP), ("DOB-PI", "DOB-PI"), ("DOB-PI+NDO2", SEC))
    write("S18", "Robustness to parameter deviations (54 s window of NREL13).", ["Condition"] + [f"{h}, {n}" for h in (E, DU) for _, n in L], [[a] + [f"{mean([y(n, ov, s, x) for x in SD], m):.{d}f}" for m, d in (("max_dev_V", 3), ("rms_du_A", 2)) for n, _ in L] for a, ov, s in V])


def tableS19():
    S, rows = Sup(), []; tq = student.ppf(.975, len(AG) - 1)
    for i, s, lab in ORD + ITEM3:
        r = [lab]
        for g in ("td3", "rta"):
            for b in ("fixed", "rule", "MPC-EMS (persistence)"):
                x = S.agents(b, i, s, "ib_rms_A")[0]; v = 100 * (S.agents(g, i, s, "ib_rms_A") / x - 1); h = tq * v.std(ddof=1) / len(v) ** .5
                r.append(f"{v.mean():+.1f} [{v.mean() - h:+.1f}, {v.mean() + h:+.1f}]; {(v < 0).sum()}/{len(v)}")
        rows.append(r)
    write("S19", "Change in RMS battery current (%): mean over ten agents, 95 % t interval, number of agents below the reference.", ["Cycle"] + [f"{g} vs. {b}" for g in ("TD3 + filter", "With RTA") for b in ("fixed", "SOC rule", "MPC-EMS")], rows)


def tableS20():
    S, rows = Sup(), []
    for n, a in enumerate(AG):
        q, r = ([z for i, s, _ in ORD for z in S.runs(g, i, s)[n]] for g in ("td3", "rta")); bad = lambda x: str(sum(level(z) >= 2 for z in x)); top = lambda x: f"{max(z['max_dev_V'] for z in x):.2f}"
        rows.append([str(a)] + [f"{S.agents('td3', i, s, 'ib_rms_A')[n]:.1f}" for i, s, _ in ORD] + [top(q), bad(q), top(r), bad(r), f"{100 * mean(r, 'rta_on_frac'):.1f}"])
    write("S20", "Results of each filtered agent.", ["Training seed"] + by_item(IB, ORD) + [E, "Runs with a shortfall, of 15", E + ", with RTA", "Runs with a shortfall, of 15, with RTA", "RTA active (%)"], rows)


SN = {"fixed": "Fixed parameters", "mpcv": "MPC-EMS, load preview†", **{f"td3_{a}": f"TD3 + filter, seed {a}" for a in AG}}


def full_cycle():
    T = {}
    for x in rd(SIM, "study_supervisors_x1.1_c10.csv"): T.setdefault(x["supervisor"], {})[x["quantity"]] = float(x["simulink"]), float(x["python"])
    return T


def tableS21():
    K = (("max_dev_V", E, 1, 3), ("ib_rms_A", IB, 1, 2), ("sat_frac", "Saturation (%)", 100, 3), ("vsc_min_V", VC, 1, 2), ("vsc_final_V", "Final v_C (V)", 1, 2))
    write("S21", "Simulink / Python results on the full US06×1.1 cycle.", ["Supervisor"] + [k[1] for k in K], [[SN[s]] + [" / ".join(f"{c * v:.{d}f}" for v in t[m]) for m, _, c, d in K] for s, t in full_cycle().items()])


def tableS22():
    T, C = full_cycle(), {x["supervisor"]: x for x in rd(SIM, "power_limit_us06_x1.1.csv")}; f = lambda s, k, d: f"{float(C[s][k]):.{d}f}"
    write("S22", "Traction power limitation during a power shortfall (Simulink, US06×1.1).", ["Supervisor", "max abs(e) without limitation (V)", "max abs(e) with limitation (V)", "RMS i_b without / with (A)", "Peak i_b with limitation (A)", "Curtailed energy (kJ)", "Peak curtailed power (kW)", "Curtailment time (s)"],
          [[SN[s], f"{T[s]['max_dev_V'][0]:.2f}", f(s, "max_dev_V", 2), f"{T[s]['ib_rms_A'][0]:.2f} / {f(s, 'ib_rms_A', 2)}", f(s, "ib_max_A", 1), f(s, "energy_curtailed_kJ", 2), f(s, "max_power_curtailed_kW", 1), f(s, "time_curtailed_s", 2)] for s in ("mpcv", "td3_33", "td3_110")])


def tableS23():
    A = {c: {x["quantity"]: x for x in rd(SIM, f"study_saturation_c{c}.csv")} for c in (4, 10)}
    K = (("min_vdc", "min v_dc (V)", 1), ("saturated_fraction_of_window", "Saturated samples (%)", 2), ("time_abs_e_above_5V_in_window", "Time with abs(e) > 5 V (s)", 2), ("time_from_5V_to_vdc_below_vb", "Time until v_dc <= v_b (ms)", 1), ("peak_ib_logged", "Peak i_b (A)", 0), ("vC_internal_at_event_start", "v_C at onset (V)", 1))
    write("S23", "Two power shortfall windows in Simulink.", ["Window", "Tier 1 law"] + [k[1] for k in K], [[w, n] + [f"{float(A[c][k][w]):.{d}f}" for k, _, d in K] for w in ("S1", "S2") for c, n in ((4, SUBM), (10, "DOB-AG, proposed"))], 2)


def tableS24():
    A, B = (rd(ROOT, "results", "power_limit", f) for f in ("with_noise.csv", "esr_mismatch.csv")); rows = []

    def rg(v, d): a, b = f"{min(v):.{d}f}", f"{max(v):.{d}f}"; return a if a == b else f"{a}–{b}"

    def add(q, s, ratio, seeds):
        f = lambda k, c=1: [float(x[k]) * c for x in q]; sat, cut = f("sat_frac", 100), f("Ecut_kJ")
        rows.append([SN[s], ratio, seeds, rg(f("max_dev_V"), 2), "< 0.001" if 0 < max(sat) < .0005 else rg(sat, 3), rg(f("n_viol"), 0), rg(f("min_ratio"), 3), rg(cut, 2 if max(cut) < 1 else 1), rg(f("tcut_s"), 2)])
    for s in ("fixed", "td3_33", "td3_110", "mpcv"):
        for d in (0, 1):
            q = [x for x in A if x["sup"] == s and float(x["D"]) == d and x["scale"] == "1.1"]; assert len(q) == 3; add(q, s, "1" if d else "no limitation", "101–103")
    for s in ("td3_110", "mpcv"):
        for d in ("0.5", "2"):
            q = [x for x in B if x["sup"] == s and float(x["D"]) == float(d) and x["seed"] == "101"]; assert len(q) == 1; add(q, s, d, "101")
    write("S24", "Traction power limitation with noise and resistance error (US06×1.1).", ["Supervisor", "Assumed / true R_esr", "Noise seed", E, "Saturated samples (%)", "Samples violating (29)", "r_min", "Curtailed energy (kJ)", "Curtailment time (s)"], rows, 3)


# ---------------------------------------------------------------- three cycles run once after the lock
CYC = (("la92", "LA92"), ("sc03", "SC03"), ("nycc", "NYCC"))
def new(f): return {tuple(x["j"]): x["r"] for x in jl(N, f)}


def new_loops(n, sc):
    T = new("t1.jsonl"); g = lambda k, c: [T[k, 0, 0, c, sc, d] for d in SD]
    write(n, f"Outer loops on the three new cycles, load ×{sc} (mean of three seeds, worst in brackets).", ["Outer loop"] + [f"{h}, {c}" for h in (E, DU, "No noise, " + E) for _, c in CYC],
          [[lab] + [f"{mean(g(k, c), 'max_dev_V'):.3f} ({max(r['max_dev_V'] for r in g(k, c)):.3f})" for c, _ in CYC] + [f"{mean(g(k, c), 'rms_du_A'):.3f}" for c, _ in CYC] + [f"{T[k, 0, 0, c, sc, 0]['max_dev_V']:.3f}" for c, _ in CYC] for k, lab in LAWS])


def tableS25(): new_loops("S25", 1.0)
def tableS26(): new_loops("S26", 1.2)


def tableS27():
    T, rows = new("t2.jsonl"), []
    for lab, k, A, r in (("Fixed parameters", "fixed", (0,), 0), ("SOC rule", "rule", (0,), 0), ("MPC-EMS, held load", "mpcp", (0,), 0), ("MPC-EMS, load preview†", "mpcv", (0,), 0), ("TD3, no filter (3 agents)", "nofilter", AG[:3], 0), ("TD3 + filter (10 agents)", "filterv2", AG, 0), ("TD3 + filter + switch (10 agents)", "filterv2", AG, 1)):
        q = lambda a, c, s: [T[k, a, r, c, s, d] for d in SD]; row = [lab]; L = [level(z) for a in A for c, _ in CYC for s in (1.0, 1.2) for z in q(a, c, s)]
        for s in (1.0, 1.2):
            for c, _ in CYC: v = np.array([mean(q(a, c, s), "ib_rms_A") for a in A]); row.append(f"{v.mean():.2f}" + (f" ± {v.std(ddof=1):.2f}" if len(A) > 1 else ""))
        rows.append(row + [f"{L.count(1)} / {L.count(2)} / {L.count(3)} ({len(L)})"])
    write("S27", "RMS battery current (A) and degradation levels on the three new cycles.", ["Supervisor"] + [f"{c}×{s}" for s in (1.0, 1.2) for _, c in CYC] + ["Level 1 / 2 / 3 (total)"], rows)


def tableS28():
    G, rows = new("gt.jsonl"), []
    for lab, k in (("Fixed parameters", "fixed"), ("TD3 + filter", "filterv2")):
        for nz in (False, True):
            q = [r for j, r in G.items() if j[0] == k and (j[5] > 0) == nz]; u = [r for r in q if r["sat"] == 0]
            ok = sum(r["e_max"] <= r["bound_e"] and r["s_max"] <= r["phi0"] + r["n_max"] + r["Omega"] and r["x_max"] <= r["phi0"] for r in u)
            rows.append([lab, "yes" if nz else "no", str(len(q)), str(sum(r["viol29"] > 0 for r in q)), str(int(sum(r["viol29"] for r in q))), f"{min(r['rmin29'] for r in q):.3f}", f"{max(r['Omega'] for r in u):.4f}", f"{max(r['e_max'] for r in u):.3f}", f"{min(r['bound_e'] for r in u):.2f}", f"{ok}/{len(u)}"])
    write("S28", "Check of Assumption 1 and Proposition A1 on the three new cycles.", ["Supervisor", "Measurement noise", "Runs", "Runs violating (29)", "Violating samples", "r_min", "Largest Ω (V)", "Largest abs(e) (V)", "Smallest bound on abs(e) (V)", "Proposition A1 holds"], rows, 2)


# ---------------------------------------------------------------- parameters
def tableS29():
    from hess.design import design_mpc
    from hess.params import build_params
    C = cfg("configs", "nominal.yaml"); v = lambda a, b: C[a][b]["value"]
    C0, cv, w = v("plant", "Cdc"), v("control", "cv"), v("control", "wci"); kp = v("control", "ks") / v("control", "phi"); kb, ks = v("plant", "Lb") * w, v("plant", "Lsc") * w
    m = design_mpc(build_params(C, 2), int(v("control", "mpc_N")), float(v("control", "mpc_wmax")))["info"]
    write("S29", "Controller gains, computed from configs/nominal.yaml.", ["Quantity", "Value"], [
        ["Inner current-loop bandwidth w_ci", f"{w} rad/s (2π × {w / 2 / np.pi:.0f} Hz)"],
        ["Battery current loop: K_p = L_b w_ci; K_i = K_p w_ci / 5", f"{kb:.3f} V/A; {kb * w / 5:,.0f} V/(A·s)"],
        ["Supercapacitor current loop: K_p = L_sc w_ci; K_i = K_p w_ci / 5", f"{ks:.3f} V/A; {ks * w / 5:.0f} V/(A·s)"],
        ["Duty ratio limits", f"0–{v('limits', 'dmax')}"],
        ["DOB-AG: λ; c_v; phi0; k_min; β", f"{v('control', 'lam'):.0f} 1/s; {cv:.0f} 1/s; {v('supervision', 'phi0')} V; {v('supervision', 'k_min'):.0f} V/s; {v('supervision', 'beta')}"],
        ["DOB-AG: τ_f; τ_env", f"{1e3 * v('supervision', 'tau_f'):.0f} ms; {1e3 * v('supervision', 'tau_env'):.0f} ms"],
        ["PI: K_P = C_dc (c_v + k'); K_I = C_dc c_v k'", f"{C0 * (cv + kp):.3f} A/V; {C0 * cv * kp:.1f} A/(V·s)"],
        ["MPC: horizon; Q; R", f"{m['N']} samples; diag({m['Q_diag'][0]:.2e}, {m['Q_diag'][1]:.2e}); {m['R']:.0f}"],
        ["MPC: gain on (e, ξ) of the unconstrained controller", f"[{m['K'][0]:.1f}, {m['K'][1]:,.0f}]"],
        ["MPC: constraint tightening at the last stage", f"{m['margin_last_stage_Vps']:.0f} V/s ({m['margin_last_stage_A']:.2f} A)"],
        ["Allocation: τ_b; v_sc,ref; k_E; P_rec,max", f"{v('control', 'taub')} s; {v('supervision', 'vsc_ref')} V; {v('supervision', 'kE')} 1/s; {v('supervision', 'Prec_max') / 1e3:.0f} kW"]], 2)


def tableS30():
    R = cfg("configs", "reduced_storage.yaml"); A = R["agent"]; v = lambda a, b: R[a][b]["value"]; p = lambda k: v("plant", k); q = lambda k: v("vehicle", k)
    write("S30", "Parameters of the plant with the small storage (configs/reduced_storage.yaml).", ["Quantity", "Value"], [
        ["Vehicle mass; rotating mass fraction", f"{q('mass'):,.0f} kg; {q('rot_frac')}"],
        ["Drag coefficient; frontal area; rolling resistance coefficient; air density", f"{q('Cd')}; {q('Af')} m²; {q('Crr')}; {q('rho_air')} kg/m³"],
        ["Drivetrain efficiency in traction / braking; share of braking energy recovered; auxiliary load", f"{q('eta_trac'):.2f} / {q('eta_regen'):.2f}; {q('regen_frac'):.2f}; {q('P_aux') / 1e3:.0f} kW"],
        ["Maximum traction / regenerative braking power", f"{q('P_trac_max') / 1e3:.0f} kW / {q('P_regen_max') / 1e3:.0f} kW"],
        ["Battery: capacity; OCV at SOC 0.7; slope of OCV; R_0", f"{p('Qb'):.0f} Ah; {p('ocv_nom'):.0f} V; {p('ocv_slope'):.0f} V per unit SOC; {1e3 * p('R0b'):.0f} mΩ"],
        ["Supercapacitor: C_sc; R_esr; voltage range; initial voltage", f"{p('Csc'):.0f} F; {1e3 * p('Resr'):.0f} mΩ; {v('limits', 'vscmin'):.0f}–{v('limits', 'vscmax'):.0f} V; {p('vsc0'):.0f} V"],
        ["Current limits I_b,max, I_sc,max", f"{v('limits', 'Ibmax'):.0f} A, {v('limits', 'Iscmax'):.0f} A"],
        ["v_dc*, C_dc, L_b, L_sc", f"{v('control', 'vref'):.0f} V, {1e3 * p('Cdc')} mF, {1e3 * p('Lb')} mH, {1e3 * p('Lsc')} mH"],
        ["Converter resistances r_b, r_sc", f"{1e3 * p('rb'):.0f} mΩ, {1e3 * p('rsc'):.0f} mΩ"],
        ["Nominal λ; c_v; k'", f"{v('control', 'lam'):.0f} 1/s; {v('control', 'cv'):.0f} 1/s; {v('control', 'ks') / v('control', 'phi'):.0f} 1/s"],
        ["Fixed supervisor τ_b, v_sc,ref; k_E, P_rec,max", f"{v('control', 'taub')} s, {v('supervision', 'vsc_ref'):.0f} V; {v('supervision', 'kE')} 1/s, {v('supervision', 'Prec_max') / 1e3:.0f} kW"],
        ["Filter box: τ_b; v_sc,ref; λ", "; ".join(f"{A[k][0]:g}–{A[k][1]:g} {u}" for k, u in (("tau_range", "s"), ("vsc_range", "V"), ("lam_range", "1/s")))],
        ["Filter rate limits per decision: ln τ_b; v_sc,ref; λ", f"{A['rate_log_tau']}; {A['rate_vsc']:.0f} V; {A['rate_lam']:.0f} 1/s"],
        ["Reserve energy E_res of filter v2", f"{A['reserve_energy_J'] / 1e3:.0f} kJ"]], 2)


def tableS31():
    M, rows = js(P, "mass_sensitivity.json"), []
    for k, lab in [("fixed", "Fixed parameters"), ("rule", "SOC rule"), ("MPC-EMS (persistence)", "MPC-EMS, held load")] + [(f"TD3 + filter v2 [s{a}]", f"TD3 + filter, seed {a}") for a in AG[:3]]:
        r = [lab]
        for i in ("us06", "wltc_high_3b"):
            x = M["runs"][f"A-DO-SMC + {k}|{i}"]; a, b = x["ref"]["ib_rms_A"], x["ib_rms_A"]; r += [f"{a:.1f} → {b:.1f}", f"{100 * (b / a - 1):+.1f}", f"{x['ref']['max_dev_V']:.2f} → {x['max_dev_V']:.2f}"]
        rows.append(r)
    write("S31", f"Effect of the supercapacitor mass (+{M['added_mass_kg']:.0f} kg, noise seed 101).", ["Supervisor"] + [f"{c}: {m}" for c in ("US06", "WLTC high") for m in (IB, "change (%)", E)], rows)


def tableS32():
    W = {}
    for r in jl(Q, "x13_wltc_extra_high.jsonl"):
        j = json.loads(r["k"]); o = j["ov"]; n = f"L{o['phi0']}" if j["ctrl"] == 3 else "bounded" if "as_kmax" in o else "tuned" if o["as_gam"] == 1e3 else "initial"; W.setdefault((n, j["lam"]), []).append(r["r"])
    assert len(W) == 18 and all(len(x) == 3 and all(z["status"] == "ok" and z["sat_frac"] == 0 for z in x) for x in W.values())
    write("S32", "The laws of Table 4 on WLTC extra-high (mean of seeds 101-103).", ["Tier 1"] + by_lam(E, U, DU),
          [[lab] + [f"{mean(W[n, l], m):.3f}" for m in ("max_dev_V", "rms_e_V", "rms_du_A") for l in LAMS] for n, lab in (("L0.0", SUBM), ("L1.75", PROP), ("L0.5", "DOB-AG, fixed 0.5 V layer"), ("initial", "DO-ASMC, initial"), ("tuned", "DO-ASMC, tuned"), ("bounded", "DO-ASMC, bounded"))])


if __name__ == "__main__":
    for n in sys.argv[1:] or [f"S{i}" for i in range(1, 33)]: globals()[f"table{n}"]()
