#!/usr/bin/env python3
"""Tier-1 laws under the schedules of the three agents of the submitted version (agent rows of Tables S4 and S9).

Step 1 runs each agent in closed loop (US06 x1.0 and x1.1, noise seed 101) and records its schedule of tau_b, v_sc,ref and lambda.
Step 2 replays that schedule open-loop for every tier-1 law, noise seeds 101-103. "co_dinh" runs use a constant lambda.
The agents are those of release V1.0, not the ones in data/agents:

    mkdir -p rerun/v1 && git archive V1.0 data/agents | tar -x -C rerun/v1
    python scripts/agent_schedule_replay.py rerun/v1/data/agents rerun/agent_schedule_replay.jsonl [processes]

Stored result: data/processed/agent_schedule_replay.jsonl. Keys: [kind, agent or lambda, law, load scale, noise seed], with kinds
vong_kin (closed loop), phat_lai (replay), co_dinh (constant) and laws cu (scaled layer), lop05 (fixed 0.5 V layer), chinh / chan / dau
(DO-ASMC tuned / bounded / initial), hi (DO-SMC, 1200 V/s)."""
import copy, json, os, sys, time
from multiprocessing import Pool
import numpy as np, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "src"))
from hess.cycles import cycle_profile  # noqa: E402
from hess.env import run_episode  # noqa: E402
from hess.supervisors import AgentSupervisor, FixedSupervisor  # noqa: E402
from hess.td3 import MLP  # noqa: E402

CFG = yaml.safe_load(open(os.path.join(ROOT, "configs", "submitted_law.yaml"), encoding="utf-8"))
AS = {"as_eps": .25, "phi0": .5}
LAW = {"cu": (3, {}), "lop05": (3, {"phi0": .5}), "chinh": (4, {**AS, "as_gam": 1e3}), "chan": (4, {**AS, "as_gam": 1e4, "as_kmax": 1200., "as_taus": .002}),
       "dau": (4, {**AS, "as_gam": 1e4}), "hi": (1, {"ks": 1200.0, "phi": 5.0})}


class Replay:
    name = "replay"
    def __init__(self, d): self.d, self.k = np.asarray(d, float)[:, 1:4], 0
    def reset(self): self.k = 0
    def decide(self, obs, info): th = self.d[min(self.k, len(self.d) - 1)].copy(); self.k += 1; return th, None


def one(a):
    agents, out, j = a; kind, case, law, sc, sd = j; cfg = copy.deepcopy(CFG); t0 = time.time(); ctrl, ov = LAW[law]
    sched = os.path.join(os.path.dirname(out), f"schedule_{case}_{sc}.npy")
    if kind == "vong_kin":
        h = cfg["agent"]["td3"]["hidden"]; m = MLP([11, h, h, 3], np.random.default_rng(0), "tanh")
        z = np.load(os.path.join(agents, f"td3_filterv2_seed{case}_best.npz")); m.load([z[f"arr_{i}"] for i in range(len(z.files))])
        sup = AgentSupervisor(cfg, m, filtered=True, version=2)
    elif kind == "phat_lai": sup = Replay(np.load(sched))
    else: cfg["control"]["lam"]["value"] = float(case); sup = FixedSupervisor(cfg)
    le = 20 if sd == 101 else 0
    ep, s = run_episode(cfg, ctrl, cycle_profile("us06", cfg, ROOT), sup, seed=sd, log_every=le, overrides={"load_scale": sc, **ov}, n_sub=5)
    if kind == "vong_kin": np.save(sched, np.array(ep.decision_log, dtype=np.float32))
    r = {k: s[k] for k in ("status", "max_dev_V", "rms_e_V", "rms_du_A", "sat_frac", "t_end_s")}
    if le:
        d = ep.log_dict(); m = d["t"] > .2; dt = np.abs(d["Dtrue"] - d["Dhat"])[m]; ks = d["ks"][m]
        r.update(ks_max=float(ks.max()), rmin=float((ks / np.maximum(dt, 1e-9)).min()), lam_min=float(d["lam"][m].min()), lam_max=float(d["lam"][m].max()))
    r["wall_s"] = time.time() - t0; return j, r


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    agents, out = (os.path.abspath(x) for x in sys.argv[1:3]); procs = int(sys.argv[3]) if len(sys.argv) > 3 else 3; A = (11, 22, 33)
    done = {json.dumps(json.loads(x)["j"]) for x in open(out)} if os.path.exists(out) else set()
    first = [["vong_kin", a, "cu", sc, 101] for a in A for sc in (1.0, 1.1)]
    then = [["co_dinh", l, w, 1.0, 101] for l in (100, 250, 800) for w in ("cu", "lop05", "chinh", "chan", "dau")]
    then += [["phat_lai", a, w, sc, sd] for sd in (101, 102, 103) for a in A for sc in (1.0, 1.1) for w in LAW]
    with Pool(procs) as pool, open(out, "a") as f:
        for jobs in (first, then):
            for j, r in pool.imap_unordered(one, [(agents, out, j) for j in jobs if json.dumps(j) not in done], chunksize=1):
                f.write(json.dumps({"j": j, "r": r}, default=float) + "\n"); f.flush(); print(j, round(r["max_dev_V"], 4), flush=True)
