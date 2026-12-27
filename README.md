# hess-adosmc-td3

Code, trained agents, processed results and Simulink model for the manuscript

> **Two-Tier Control of Battery–Supercapacitor Electric Vehicles: Disturbance-Compensated Feedback with Adaptive Gain and
> Safety-Filtered Energy Supervision**, Vo Quang Vinh and Vo Thanh Ha (manuscript submitted; the title may change).

Archived release v2.0.0: [doi:10.5281/zenodo.25675460](https://doi.org/10.5281/zenodo.25675460)

This is version 2. Version 1 (release `V1.0`) belongs to an earlier manuscript with a different control law; its results are superseded.

## What is studied

A battery–supercapacitor hybrid energy storage system on a DC bus, with two control tiers:

* **Tier 1** regulates the bus voltage. The proposed law, **DOB-AG**, is feedback with disturbance compensation whose gain is adapted
  from an online estimate of the observer error, inside a fixed boundary layer of 1.75 V (nominal observer gain 150 1/s).
* **Tier 2** is a TD3 supervisor that sets the power-allocation time constant, the supercapacitor voltage reference and the observer gain
  every 0.1 s, behind a safety filter. It is compared with fixed parameters, a SOC rule and predictive supervisors (MPC-EMS).

**Everything is an offline simulation of an averaged model.** There is no experimental or hardware-in-the-loop data. Vehicle and battery
parameters come from published measurements on a Tesla Model 3 (Rosenberger et al., WEVJ 15(6):268, 2024); the remaining values are design
choices. Every value carries a source tag in `configs/nominal.yaml`.

The unfavourable results are included: no improvement over DOB-PI on the WLTC cycles, the voltage sags on US06 with 10 % more load, the
violations of the observer-error assumption, and the predictive supervisor that outperforms TD3.

## Names

The code was frozen before the final names were chosen, so some identifiers differ from the paper.

| In the paper | In the code and data |
|---|---|
| DOB-AG (proposed) | controller code 3 with `phi0 = 1.75`; `A-DO-SMC` in many identifiers, `FL-NDO1` in `outer_loop_study` |
| A-DO-SMC, scaled boundary layer (law of `V1.0`) | controller code 3 with `phi0 = 0`; "submitted" in some labels |
| Variant with adaptive λ | `NEW` in `outer_loop_study`, laws 8 and 9 in `simulink` |
| DO-ASMC | controller code 4, `asmc_*` |
| Safety switch on the supercapacitor voltage | `RTA`, `r1_rta.py` |
| Safety filter | filter v2, `td3_filterv2_*` |

Python controller codes: 0 PI, 1 DO-SMC, 2 robust MPC, 3 DOB-AG / A-DO-SMC, 4 DO-ASMC, 5 DOB-PI. The Simulink model numbers its laws
differently, see `simulink/README.md`. A few file names are Vietnamese because they are part of a hash lock or of the stored results:
`KHOA` = lock, `danh_gia` = evaluation, `tang1_chot` = final tier 1, `bien_nhieu` = bound under noise, `doi_chung` = control comparison,
`luat_cu` = previous law, `on_dinh_tuyen_tinh` = linear stability, `vi_tri_vi_pham` = where the condition is violated, `sach` = noise-free.

## Layout

```
configs/            nominal.yaml (all parameters), submitted_law.yaml (law of V1.0), reduced_storage.yaml (sizing study)
src/hess/           simulator, tier-1 kernels (numba), RL environment, NumPy TD3, supervisors, safety filter
scripts/            training, evaluation, checks, tables and figures
data/agents/        trained TD3 actors: ten seeds with the filter (v2), three without, three with the earlier filter v1
data/cycles/        third-party speed profiles (own terms, see data/cycles/README.md)
data/processed/     result files behind the tables
outer_loop_study/   comparison of outer loops at equal control effort (Table 5, Fig. 5), with its own kernel
new_cycles/         LA92, SC03 and NYCC, run once after the design was locked (Table 10)
simulink/           independent Simulink implementation, MATLAB studies and their results
results/            generated tables and figures; results/power_limit: supplementary traction-power limit
archive_reduced_storage/   results of the earlier reduced-storage plant
reproduce.py        reruns the simulations of a table and compares them with the stored results
tests/              self-checks of the simulator, filter and TD3 code
```

## Install

```bash
git clone https://github.com/VothanhHa-lab/hess-adosmc-td3.git
cd hess-adosmc-td3
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
```

`requirements.txt` lists the versions used. PyTorch is not needed.

## Check, rebuild, rerun

```bash
python reproduce.py check            # library versions, hashes of the locked files
python reproduce.py quick            # 7 simulations against stored results, a few minutes
python scripts/make_tables.py        # Tables 3-10, A2, A3 from the stored results, no simulation
python scripts/make_figures.py       # Figures 3-7 (some are simulated again, about three minutes)
python scripts/make_diagrams.py      # Figures 1-2
python scripts/make_supplement_tables.py    # Tables S1-S32 from the stored results, no simulation
python scripts/make_supplement_figures.py   # Figures S1-S4 from the stored results, no simulation
```

To rerun the simulations behind a table:

| Paper | Stored data | Rerun |
|---|---|---|
| Table 2 (parameters) | `configs/nominal.yaml` | – |
| Table 3 | `data/processed/r1_tang1_chot_*.jsonl`, `r1_tier1_baselines.json` | `python reproduce.py table3` |
| Table 4 | `asmc_compare.json`, `r1_tradeoff.json`, `r1_tang1_chot_*.jsonl`, `ks_max_proposed_us06.json` | `python reproduce.py table4` |
| Table 5 | `outer_loop_study/results/x9_test.jsonl`, `lock.json` | `python reproduce.py table5` |
| Tables 6 and 8, "Five test cases" of Table 7 | `eval_results.json`, `r1_eval_locked.json`, `r1_rta_design.json` | `python reproduce.py table6` |
| "Three cycles added later" of Table 7 | same files | `python reproduce.py table7` |
| Table 9 | `bus_sag_events_us06x1.1.json` | `python reproduce.py table9` (whole-run metrics) |
| Table 10 | `new_cycles/results/*.jsonl` | `python new_cycles/run.py t1`, `t2`, `gt` |
| Table A1 | none, computed on the fly | `python scripts/noise_floor.py` |
| Table A2 | `r1_tang1_chot_*.jsonl` | `python scripts/r1_tang1_chot.py chot` |
| Table A3 | `r1_bien_nhieu_chot.jsonl` | `python scripts/r1_bien_nhieu.py chot` |
| Figs 3–7 | the files above | `python scripts/make_figures.py` |
| Tables S1–S3, S15 | `r1_tier1_baselines.json`, `r1_tang1_chot_chot.jsonl`, `timing_two_tier.json` | `r1_tier1_baselines.py`, `r1_tang1_chot.py` |
| Tables S4, S9 | files of Table 4, `lambda_robustness.json`, `agent_schedule_replay.jsonl` | `asmc_compare.py`, `lambda_robustness.py`, `agent_schedule_replay.py` |
| Tables S5, S6, S19, S20 | files of Table 6 | `evaluate.py`, `r1_eval_locked.py` |
| Table S7 | `resistive_losses.json` | `evaluate.py`, then `resistive_losses.py` |
| Tables S8, S30 | `archive_reduced_storage/`, `configs/reduced_storage.yaml` | – |
| Tables S10–S12, S17 | `r1_tradeoff.json`, `r1_dosmc_ci.json` | `r1_tradeoff.py`, `r1_dosmc_ci.py` |
| Tables S13, S21–S23, Figs S1–S3 | `simulink/results/` | `simulink/run_all.m`, then `simulink/tools/collect_windows.py` |
| Table S14 | `r1_vsc_chot.json` | `r1_vsc_chot.py` |
| Tables S16, S18, S32 | `outer_loop_study/results/x12_sach.jsonl`, `x6.jsonl`, `x13_wltc_extra_high.jsonl` | `outer_loop_study/scripts/x12.py`, `x6.py`, `x13_wltc_extra_high.py` |
| Table S24 | `results/power_limit/` | `power_limit.py` |
| Tables S25–S28 | `new_cycles/results/*.jsonl` | `new_cycles/run.py` |
| Table S29 | `configs/nominal.yaml` | – |
| Table S31 | `mass_sensitivity.json` | `mass_sensitivity.py` |
| Fig. S4 | `data/agents/*.json` | `train.py` |

Data files without a folder are in `data/processed/`, scripts without a folder in `scripts/`. `--seed 101` restricts `reproduce.py` to one noise seed and `--procs N` sets the number of
processes. The scripts of the last rows overwrite or extend their stored file, so work in a copy. Results are deterministic on one machine;
between machines rounding can differ. The loop closed by TD3 or MPC-EMS amplifies such differences, most of all in runs with a power
shortfall, and `reproduce.py` states the tolerance it uses for each group.

Training and full evaluation: `scripts/reserve_stat.py`, `train.py`, `validation_baselines.py`, `mpc_ems_select.py`, `evaluate.py`,
`r1_eval_locked.py`. `train.py` overwrites the shipped agents.

The scripts `lambda_robustness.py`, `asmc_*.py`, `tier1_m3.py`, `r1_tradeoff.py`, `r1_tier1_baselines.py`, `r1_dosmc_ci.py`,
`r1_wltc_fixed_layer.py` and `r1_assumption_fixed_layer.py` read `configs/submitted_law.yaml`, the configuration with which their stored
results were made. The proposed law enters those studies as an explicit override.

## Data protocol and design lock

| Set | Cycles |
|---|---|
| Training and tuning | UDDS, HWFET, NREL13, one TSDC trip |
| Validation | WLTC low; WLTC medium ×1.0 and ×1.6 |
| Test | US06 ×1.0 and ×1.1; WLTC high; WLTC extra-high ×1.0 and ×1.2 |
| Three cycles added later | WMTC, FTP-MC1b, first 1200 s of the long-haul cycle |
| Run once after the lock | LA92, SC03, NYCC, ×1.0 and ×1.2 |

The test cycles were already known, and tier-1 results on them had been seen, when the final tier-1 law and the safety switch were chosen.
They are therefore not independent evidence for those choices. For that reason the design was frozen on 24 December 2026 and three cycles
that had never been simulated were run once. `data/processed/r1_design_lock.json` and `new_cycles/KHOA.json` hold the time, the protocol and
the SHA-256 of every file involved:

```bash
python reproduce.py check
python new_cycles/run.py check
```

The locked files must not be edited, which is why some old names and comments remain. The lock is the authors' own record, not a
third-party timestamp. The traction-power limit in `results/power_limit/` was tried after the lock as a supplementary test. It is not part of
the proposed method. In these files, column `D` is the assumed ESR divided by the true ESR, and 0 means no limit.

In `outer_loop_study`, the scripts read and write the current folder: run them from `outer_loop_study/results`, for example
`python ../scripts/x9.py`. Finished runs in the `.jsonl` files are skipped.

## Not in this repository

* Raw time series of each run (about 0.4 GB); `scripts/evaluate.py` regenerates them.
* The full Simulink logs `sim_*.mat` (about 70 MB). `run_all.m` writes them again; the values behind the tables and figures are in `simulink/results/`.
* The manuscript itself.

## Licences

* **Code** (`src/`, `scripts/`, `simulink/*.m`, `configs/`, and other source files): MIT, see `LICENSE`.
* **Trained agents, processed results, tables, figures**: CC BY 4.0, see `DATA_LICENSE.md`.
* **Speed profiles** in `data/cycles/` and `new_cycles/data/`: third-party data, not covered by the two licences above. See `data/cycles/README.md`.

## Citing and contact

See `CITATION.cff`. Questions about the code: please open a GitHub issue.
