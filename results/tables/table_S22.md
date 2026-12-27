**Table S22.** Traction power limitation during a power shortfall (Simulink, US06×1.1).

| Supervisor | max abs(e) without limitation (V) | max abs(e) with limitation (V) | RMS i_b without / with (A) | Peak i_b with limitation (A) | Curtailed energy (kJ) | Peak curtailed power (kW) | Curtailment time (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MPC-EMS, load preview† | 170.97 | 0.86 | 68.50 / 68.50 | 161.0 | 0.25 | 2.7 | 0.14 |
| TD3 + filter, seed 33 | 0.97 | 0.97 | 70.75 / 70.75 | 161.3 | 0.00 | 0.0 | 0.00 |
| TD3 + filter, seed 110 | 186.00 | 0.98 | 78.89 / 75.32 | 161.1 | 238.24 | 69.6 | 11.84 |
