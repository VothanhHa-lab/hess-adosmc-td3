# Drive-cycle speed profiles (third-party data)

These 1 Hz speed profiles were not made by the authors of this repository and are **not** covered by its MIT or CC BY 4.0 licences.

## In this folder: from NREL FASTSim

Copied unmodified from https://github.com/NREL/fastsim (branch `fastsim-2`), commit `63808be8d09cb191047b536a2b9b7f883dbbd0c3`
(`SOURCE_COMMIT.txt`). That repository is distributed under the Apache License 2.0; its licence and notice at that commit are reproduced here as
`FASTSIM_LICENSE` and `FASTSIM_NOTICE`.

| File | Cycle | Use |
|---|---|---|
| `udds.csv`, `hwfet.csv`, `NREL13.csv`, `TSDC_tripno_42648_cycle.csv` | UDDS, HWFET, NREL13, one TSDC trip | training |
| `wltc_low_3.csv`, `wltc_medium_3b.csv` | WLTC low, medium | validation |
| `us06.csv`, `wltc_high_3b.csv`, `wltc_extrahigh_3.csv` | US06, WLTC high, extra-high | test |
| `wmtc_all.csv`, `ftpmc1b.csv`, `longHaulDriveCycle.csv` | WMTC, FTP-MC1b, long-haul | added later |

FASTSim states no separate terms for individual cycle files. The name of `TSDC_tripno_42648_cycle.csv` points to NREL's Transportation Secure
Data Center; the FASTSim repository distributes it without further terms. If in doubt, fetch the files from FASTSim at the commit above.

## In `new_cycles/data/cycles/`: from the US EPA

`la92.csv`, `sc03.csv` and `nycc.csv` were converted to the same column format from the Dynamometer Drive Schedules published by the United
States Environmental Protection Agency:

* https://www.epa.gov/sites/default/files/2015-10/la92dds.txt
* https://www.epa.gov/sites/default/files/2015-10/sc03col.txt
* https://www.epa.gov/system/files/other-files/2025-03/epa-new-york-city-cycle.txt

Please cite FASTSim (NREL) and the EPA when using these files.
