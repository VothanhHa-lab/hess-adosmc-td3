#!/usr/bin/env python3
"""Rerun or check the evaluation on LA92, SC03 and NYCC.

    python new_cycles/run.py check          compare every locked file with the hashes in KHOA.json
    python new_cycles/run.py t1|t2|gt|d     rerun one part and compare it with the stored results (t1: 192 runs, t2: 486, gt: 264)
    python new_cycles/run.py t1 --first 8   only the first 8 runs of the part

danh_gia.py ("evaluation") is the script that was hashed on 24 December 2026 before the first run. It is kept byte for byte,
so it still expects the folder names used at that time. This wrapper builds that layout in a temporary folder and calls it.
Old name -> name in this repository:  code_chot -> repository root;  thu_nghiem_bo_quan_sat -> outer_loop_study;  chu_trinh_moi -> new_cycles;  ket_qua -> results
"""
import json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)


def layout(tmp):
    ig = shutil.ignore_patterns("__pycache__")
    for a, b in (("src", "code_chot/src"), ("configs", "code_chot/configs"), ("scripts", "code_chot/scripts"), ("data", "code_chot/data"), ("outer_loop_study/src", "thu_nghiem_bo_quan_sat/src"),
                 ("outer_loop_study/configs", "thu_nghiem_bo_quan_sat/configs"), ("outer_loop_study/results", "thu_nghiem_bo_quan_sat/ket_qua"), ("new_cycles/data", "chu_trinh_moi/data"), ("new_cycles/src_D", "chu_trinh_moi/src_D")):
        shutil.copytree(os.path.join(ROOT, a), os.path.join(tmp, b), ignore=ig)
    d = os.path.join(tmp, "chu_trinh_moi"); os.makedirs(os.path.join(d, "ket_qua"))
    for f in ("danh_gia.py", "KHOA.json"): shutil.copy(os.path.join(HERE, f), d)
    return d


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else "check"; first = int(sys.argv[sys.argv.index("--first") + 1]) if "--first" in sys.argv else None
    if part not in ("check", "t1", "t2", "gt", "d"): sys.exit(__doc__)
    with tempfile.TemporaryDirectory() as tmp:
        d = layout(os.path.realpath(tmp)); sys.path.insert(0, d); sys.argv = ["danh_gia.py", "t2" if part == "check" else part]
        os.environ["PYTHONPATH"] = os.pathsep.join([d, os.environ.get("PYTHONPATH", "")]); import danh_gia as E
        lock = json.load(open(os.path.join(HERE, "KHOA.json"), encoding="utf-8"))
        assert lock["sha256"] == E.files(), "a locked file was changed"; print(f"{len(lock['sha256'])} locked files unchanged since {lock['locked_at']}")
        if part == "check": return
        if part == "d": shutil.copy(os.path.join(HERE, "results", "t2.jsonl"), os.path.join(d, "ket_qua"))
        J = E.jobs(E.CYC, E.SCALE)[:first]; out = os.path.join(d, "ket_qua", part + ".jsonl"); E.run(J, out)
        rd = lambda p: {tuple(x["j"]): x["r"] for x in map(json.loads, open(p, encoding="utf-8"))}
        new, old = rd(out), rd(os.path.join(HERE, "results", part + ".jsonl")); worst = {}
        for j in new:
            assert new[j].get("status") == old[j].get("status"), (j, new[j], old[j])
            for k in ("max_dev_V", "ib_rms_A", "Omega", "e_max", "viol29"):
                if k in old[j]: worst[k] = max(worst.get(k, 0), abs(new[j][k] - old[j][k]))
        print(len(new), "runs; largest difference from the stored results:", worst)


if __name__ == "__main__": main()
