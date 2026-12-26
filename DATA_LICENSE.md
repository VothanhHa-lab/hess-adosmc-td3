# Data licences

| Path | Origin | Terms |
|---|---|---|
| `data/agents/`, `archive_reduced_storage/agents/`, network weights in `simulink/data/` | trained by the authors with this code | CC BY 4.0 |
| `data/processed/`, `results/`, `outer_loop_study/results/`, `new_cycles/results/`, `simulink/results/`, `archive_reduced_storage/processed/` | computed by the authors with this code | CC BY 4.0 |
| `data/cycles/*.csv`, and the load profiles derived from them in `simulink/data/` | **third party**, NREL FASTSim, commit `63808be8d09cb191047b536a2b9b7f883dbbd0c3` | not relicensed; see `data/cycles/README.md` |
| `new_cycles/data/cycles/*.csv` | **third party**, US EPA drive schedules, converted to CSV | not relicensed; see `data/cycles/README.md` |

CC BY 4.0: https://creativecommons.org/licenses/by/4.0/

No measured vehicle data are included. The Tesla Model 3 values in `configs/nominal.yaml` are parameters quoted from Rosenberger et al.
(World Electric Vehicle Journal 15(6):268, 2024).

When redistributing the repository, keep `data/cycles/README.md`, `SOURCE_COMMIT.txt`, `FASTSIM_LICENSE` and `FASTSIM_NOTICE` with the cycle files.
