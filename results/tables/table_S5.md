**Table S5.** Metrics of the supervisors (TD3: mean ± standard deviation over the agents).

| Cycle | Supervisor | max abs(e) (V) | RMS i_b (A) | Saturation (%) | min v_C (V) | Stopped runs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| US06 | Fixed parameters | 0.66 | 81.7 | 0.00 | 287 | 0 |
| US06 | SOC rule | 0.65 | 71.4 | 0.00 | 270 | 0 |
| US06 | MPC-EMS, held load | 0.65 | 65.1 | 0.00 | 219 | 0 |
| US06 | MPC-EMS, load preview† | 0.65 | 62.1 | 0.00 | 216 | 0 |
| US06 | TD3, no filter | 185.88 ± 12.35 | 73.4 ± 4.0 | 1.86 ± 1.04 | 187 ± 0 | 0 |
| US06 | TD3 + filter | 17.76 ± 54.45 | 69.9 ± 4.4 | 0.05 ± 0.15 | 226 ± 17 | 0 |
| US06 | TD3 + filter + RTA | 0.57 ± 0.05 | 73.5 ± 3.7 | 0.00 ± 0.00 | 246 ± 6 | 0 |
| WLTC high | Fixed parameters | 0.21 | 42.8 | 0.00 | 311 | 0 |
| WLTC high | SOC rule | 0.21 | 38.1 | 0.00 | 298 | 0 |
| WLTC high | MPC-EMS, held load | 0.20 | 32.0 | 0.00 | 247 | 0 |
| WLTC high | MPC-EMS, load preview† | 0.20 | 31.3 | 0.00 | 245 | 0 |
| WLTC high | TD3, no filter | 0.42 ± 0.15 | 36.3 ± 5.7 | 0.00 ± 0.00 | 192 ± 8 | 0 |
| WLTC high | TD3 + filter | 0.21 ± 0.02 | 36.0 ± 1.7 | 0.00 ± 0.00 | 260 ± 7 | 0 |
| WLTC high | TD3 + filter + RTA | 0.21 ± 0.02 | 37.1 ± 2.4 | 0.00 ± 0.00 | 265 ± 2 | 0 |
| WLTC extra-high | Fixed parameters | 0.17 | 75.3 | 0.00 | 311 | 0 |
| WLTC extra-high | SOC rule | 0.17 | 73.6 | 0.00 | 293 | 0 |
| WLTC extra-high | MPC-EMS, held load | 0.17 | 69.5 | 0.00 | 231 | 0 |
| WLTC extra-high | MPC-EMS, load preview† | 0.17 | 69.6 | 0.00 | 231 | 0 |
| WLTC extra-high | TD3, no filter | 54.68 ± 93.97 | 69.2 ± 0.7 | 0.20 ± 0.35 | 193 ± 8 | 0 |
| WLTC extra-high | TD3 + filter | 0.19 ± 0.01 | 71.2 ± 0.9 | 0.00 ± 0.00 | 254 ± 12 | 0 |
| WLTC extra-high | TD3 + filter + RTA | 0.20 ± 0.02 | 72.7 ± 1.4 | 0.00 ± 0.00 | 265 ± 1 | 0 |
| WLTC extra-high×1.2 | Fixed parameters | 0.18 | 89.6 | 0.00 | 295 | 0 |
| WLTC extra-high×1.2 | SOC rule | 0.18 | 88.0 | 0.00 | 284 | 0 |
| WLTC extra-high×1.2 | MPC-EMS, held load | 0.18 | 84.9 | 0.00 | 217 | 0 |
| WLTC extra-high×1.2 | MPC-EMS, load preview† | 0.18 | 84.2 | 0.00 | 217 | 0 |
| WLTC extra-high×1.2 | TD3, no filter | 111.06 ± 95.75 | 83.7 ± 0.6 | 1.64 ± 1.55 | 188 ± 2 | 0 |
| WLTC extra-high×1.2 | TD3 + filter | 0.19 ± 0.01 | 85.7 ± 0.9 | 0.00 ± 0.00 | 246 ± 15 | 0 |
| WLTC extra-high×1.2 | TD3 + filter + RTA | 0.22 ± 0.03 | 86.5 ± 1.3 | 0.00 ± 0.00 | 257 ± 6 | 0 |
| US06×1.1 | Fixed parameters | 0.69 | 88.1 | 0.00 | 274 | 0 |
| US06×1.1 | SOC rule | 0.68 | 77.5 | 0.00 | 261 | 0 |
| US06×1.1 | MPC-EMS, held load | 0.68 | 72.0 | 0.00 | 208 | 0 |
| US06×1.1 | MPC-EMS, load preview† | 171.02 | 68.5 | 0.01 | 203 | 0 |
| US06×1.1 | TD3, no filter | 192.39 ± 5.46 | 81.4 ± 3.0 | 2.37 ± 0.99 | 187 ± 0 | 0 |
| US06×1.1 | TD3 + filter | 18.90 ± 57.96 | 76.5 ± 4.5 | 0.15 ± 0.47 | 217 ± 13 | 0 |
| US06×1.1 | TD3 + filter + RTA | 0.59 ± 0.05 | 80.6 ± 3.3 | 0.00 ± 0.00 | 238 ± 8 | 0 |
