#!/usr/bin/env python3
"""Rerun the simulations behind the main result tables and compare every run with the stored result.

    python reproduce.py check                 library versions and hashes of the locked files, no simulation
    python reproduce.py quick                 7 runs, a few minutes including compilation
    python reproduce.py table3                also: table4, table5, table6, table7, table9
        table6 covers Tables 6 and 8 and the column "Five test cases" of Table 7; table7 covers the column "Three cycles added later"

Options:  --seed 101     one noise seed only (three times faster)
          --procs 4      number of parallel processes (default: CPU count minus 2)
          --fresh        ignore the runs already finished

Finished runs are appended to rerun/<command>.jsonl, so an interrupted command can simply be repeated. The comparison is written
to rerun/<command>_comparison.csv. Stored values: data/processed/reproduce_reference.json. The tables themselves are printed by
scripts/make_tables.py. This file contains no control law; the laws are in src/hess and outer_loop_study/src/hess.
"""
import argparse, copy, csv, hashlib, json, os, sys, time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(_v, "1")
ROOT = os.path.dirname(os.path.abspath(__file__)); OUTER = os.path.join(ROOT, "outer_loop_study"); OUT = os.path.join(ROOT, "rerun")
CODE = None


def load(cmd):
    """Table 5 uses the kernel with the second-order observer and the adaptive observer gain; all others use the locked kernel."""
    global CODE
    import yaml
    base = OUTER if cmd == "table5" else ROOT; sys.path.insert(0, os.path.join(base, "src"))
    from hess.cycles import cycle_profile
    from hess.env import run_episode
    from hess.supervisors import FixedSupervisor
    CODE = dict(cfg=yaml.safe_load(open(os.path.join(base, "configs", "nominal.yaml"), encoding="utf-8")), cyc=cycle_profile, run=run_episode, fix=FixedSupervisor)
    if cmd != "table5":
        sys.path.insert(0, os.path.join(ROOT, "scripts")); import evaluate, r1_rta
        CODE.update(sup=evaluate.make_sup, rta=r1_rta.RTASupervisor)


def key(j): return json.dumps({k: v for k, v in j.items() if k not in ("expected", "name")}, sort_keys=True)


def one(j):
    t0 = time.time(); cfg = copy.deepcopy(CODE["cfg"]); kw = {}
    if j["type"] == "tier1":                     # outer loop alone, fixed supervisor
        cfg["control"]["lam"]["value"] = j["lam"]; sup, ctrl, ov = CODE["fix"](cfg), j["ctrl"], j["overrides"]
    else:                                        # supervisor on top of the proposed law
        tag = {"nofilter": "td3_nofilter_seed%s", "filterv2": "td3_filterv2_seed%s"}.get(j["kind"])
        sup, ctrl, ov = CODE["sup"](cfg, j["kind"], tag and tag % j["agent"]), 3, {}
        if j["margin"] is not None: sup = CODE["rta"](cfg, sup, j["margin"])
        kw = dict(t_start=j["t_start"], duration=j["duration"] or None)
    try:
        _, s = CODE["run"](cfg, ctrl, CODE["cyc"](j["item"], cfg, ROOT), sup, seed=j["seed"], overrides={"load_scale": j["scale"], **ov}, n_sub=5, **kw)
    except Exception as ex:                      # a failed run is recorded and does not stop the others
        return key(j), {"status": f"ERROR: {type(ex).__name__}: {ex}", "seconds": time.time() - t0}
    r = {k: (s[k] if isinstance(s[k], str) else float(s[k])) for k in ("status", "max_dev_V", "rms_e_V", "rms_du_A", "sat_frac", "ib_rms_A", "vsc_min_V")}
    return key(j), {**r, "seconds": time.time() - t0}


def run(cmd, J, procs, fresh):
    from concurrent.futures import ProcessPoolExecutor, as_completed
    import multiprocessing as mp
    os.makedirs(OUT, exist_ok=True); f = os.path.join(OUT, cmd + ".jsonl"); done = {}
    if os.path.exists(f) and fresh: os.replace(f, f + ".old")
    if os.path.exists(f):
        for line in open(f, encoding="utf-8"):
            try: k, r = json.loads(line)
            except ValueError: continue          # line cut by an interruption
            if not r["status"].startswith("ERROR"): done[k] = r
    todo = [j for j in J if key(j) not in done]; todo.sort(key=lambda j: -{"wmtc_all": 1800, "ftpmc1b": 1874, "longHaulDriveCycle": 1200, "us06": 600}.get(j["item"], 400))
    print(f"{len(J)} runs, {len(todo)} to do, {procs} processes (the first run also compiles the code)", flush=True); t0 = time.time()
    if todo:
        with ProcessPoolExecutor(min(procs, len(todo)), mp_context=mp.get_context("spawn"), initializer=load, initargs=(cmd,)) as p, open(f, "a", encoding="utf-8") as o:
            F = [p.submit(one, j) for j in todo]
            try:
                for i, q in enumerate(as_completed(F), 1):
                    k, r = q.result(); done[k] = r; o.write(json.dumps([k, r]) + "\n"); o.flush(); g = time.time() - t0
                    if i % max(1, len(todo) // 20) == 0 or i == len(todo): print(f"  {i}/{len(todo)}, {g / 60:.1f} min elapsed, about {g / i * (len(todo) - i) / 60:.1f} min left", flush=True)
            except KeyboardInterrupt:
                p.shutdown(wait=False, cancel_futures=True); print("\nStopped. Repeat the command to continue."); sys.exit(1)
    return [(j, done[key(j)]) for j in J]


def level(r): return 3 if r["status"] != "ok" else 2 if r["sat_frac"] > 0 else 1 if r["max_dev_V"] > 5 else 0


def tolerance(j):
    """(V for max|e|, A for the RMS battery current). TD3 and MPC-EMS close a loop that amplifies rounding errors, and runs with
    saturated samples (power shortfall or divergence) are more sensitive still, so they get wider limits."""
    if j["expected"]["sat_frac"] > 0: return 1., 1.
    return (.01, .1) if j["type"] == "supervisor" and j["kind"] not in ("fixed", "rule") else (.001, .001)


def compare(cmd, Q):
    f = os.path.join(OUT, cmd + "_comparison.csv"); bad = []; dv = {}
    with open(f, "w", newline="", encoding="utf-8") as o:
        w = csv.writer(o); w.writerow("name,agent,lambda,cycle,load_scale,noise_seed,max_dev_V,stored_max_dev_V,difference_V,ib_rms_A,stored_ib_rms_A,difference_A,sat_frac,stored_sat_frac,within_tolerance,status,seconds".split(","))
        for j, r in Q:
            a = j["expected"]; e = i = float("nan"); ok = False
            if not r["status"].startswith("ERROR"):
                e, i, n = abs(r["max_dev_V"] - a["max_dev_V"]), abs(r["ib_rms_A"] - a["ib_rms_A"]), tolerance(j)
                ok = e <= n[0] and i <= n[1] and level(r) == level(a); dv.setdefault(n, []).append((e, i))
            if not ok: bad.append((j, r, e, i))
            w.writerow([j["name"], j.get("agent") or "", j.get("lam", ""), j["item"], j["scale"], j["seed"], r.get("max_dev_V", ""), a["max_dev_V"], e, r.get("ib_rms_A", ""), a["ib_rms_A"], i, r.get("sat_frac", ""), a["sat_frac"], ok, r["status"], round(r["seconds"], 1)])
    print(f"\n{len(Q) - len(bad)}/{len(Q)} runs agree with the stored results within the tolerance.")
    for n, v in sorted(dv.items()): print(f"  tolerance {n[0]:g} V, {n[1]:g} A: {len(v)} runs, largest difference {max(x[0] for x in v):.2g} V and {max(x[1] for x in v):.2g} A")
    for j, r, e, i in bad[:20]: print(f"  OUTSIDE: {j['name']}, agent {j.get('agent')}, lambda {j.get('lam', '-')}, {j['item']} x{j['scale']}, seed {j['seed']}: {e:.3g} V, {i:.3g} A ({r['status']})")
    print("Run by run:", os.path.relpath(f, ROOT)); return not bad


def check():
    import platform; print("Python", platform.python_version(), platform.platform(), "|", os.cpu_count(), "CPUs"); ok = True
    for m in ("numpy", "scipy", "numba", "yaml"):
        try: print(f"  {m:6s} {getattr(__import__(m), '__version__', '?')}")
        except ImportError as e: ok = False; print(f"  MISSING {m}: {e}")
    if not ok: print("Install the libraries: python -m pip install -r requirements.txt"); return False
    L = json.load(open(os.path.join(ROOT, "data", "processed", "r1_design_lock.json"), encoding="utf-8")); H = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    bad = [f for f, h in L["sha256"].items() if not os.path.exists(os.path.join(ROOT, f)) or H(os.path.join(ROOT, f)) != h]
    print(f"Design locked on {L['locked_at'][:10]}: {len(L['sha256']) - len(bad)}/{len(L['sha256'])} files unchanged" + (f"; CHANGED: {bad}" if bad else "")); return not bad


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("command", choices=["check", "quick", "table3", "table4", "table5", "table6", "table7", "table9"]); a.add_argument("--seed", type=int, choices=(101, 102, 103))
    a.add_argument("--procs", type=int, default=max(1, (os.cpu_count() or 2) - 2)); a.add_argument("--fresh", action="store_true"); a = a.parse_args(); ok = check()
    if a.command == "check" or not ok: sys.exit(0 if ok else 1)
    J = json.load(open(os.path.join(ROOT, "data", "processed", "reproduce_reference.json"), encoding="utf-8"))[a.command]
    if a.seed: J = [j for j in J if j["seed"] == a.seed]
    if not J: sys.exit("this command has no run with that noise seed")
    sys.exit(0 if compare(a.command, run(a.command, J, max(1, a.procs), a.fresh)) else 1)


if __name__ == "__main__": main()
