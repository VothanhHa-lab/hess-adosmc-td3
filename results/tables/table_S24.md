**Table S24.** Traction power limitation with noise and resistance error (US06×1.1).

| Supervisor | Assumed / true R_esr | Noise seed | max abs(e) (V) | Saturated samples (%) | Samples violating (29) | r_min | Curtailed energy (kJ) | Curtailment time (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed parameters | no limitation | 101–103 | 0.67–0.69 | 0.000 | 13–20 | 0.852–0.929 | 0.00 | 0.00 |
| Fixed parameters | 1 | 101–103 | 0.67–0.69 | 0.000 | 13–20 | 0.852–0.929 | 0.00 | 0.00 |
| TD3 + filter, seed 33 | no limitation | 101–103 | 0.60–0.64 | 0.000 | 34–45 | 0.788–0.872 | 0.00 | 0.00 |
| TD3 + filter, seed 33 | 1 | 101–103 | 0.60–0.64 | 0.000 | 34–45 | 0.788–0.872 | 0.00 | 0.00 |
| TD3 + filter, seed 110 | no limitation | 101–103 | 183.73–184.08 | 1.478–1.488 | 191639–193565 | 0.028–0.029 | 0.00 | 0.00 |
| TD3 + filter, seed 110 | 1 | 101–103 | 0.62–0.66 | 0.161–0.162 | 11179–11570 | 0.347–0.382 | 195.0–198.6 | 10.90–10.96 |
| MPC-EMS, load preview† | no limitation | 101–103 | 170.74–171.18 | 0.012–0.013 | 5373–5455 | 0.009–0.012 | 0.00 | 0.00 |
| MPC-EMS, load preview† | 1 | 101–103 | 0.67–0.69 | 0.001–0.002 | 115–123 | 0.443–0.504 | 0.26 | 0.13–0.14 |
| TD3 + filter, seed 110 | 0.5 | 101 | 0.66 | 0.547 | 72101 | 0.169 | 190.0 | 10.73 |
| TD3 + filter, seed 110 | 2 | 101 | 0.66 | 0.019 | 403 | 0.648 | 199.4 | 10.98 |
| MPC-EMS, load preview† | 0.5 | 101 | 0.67 | 0.004 | 400 | 0.218 | 0.20 | 0.10 |
| MPC-EMS, load preview† | 2 | 101 | 0.67 | < 0.001 | 26 | 0.916 | 0.41 | 0.17 |
