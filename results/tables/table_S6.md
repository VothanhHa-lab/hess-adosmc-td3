**Table S6.** Results on the three added cycles (noise seed 101).

| Cycle | Supervisor | max abs(e) (V) | RMS i_b (A) | Saturation (%) | min v_C (V) | Stopped runs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| WMTC | Fixed parameters | 0.30 | 55.3 | 0.00 | 300 | 0 |
| WMTC | SOC rule | 0.30 | 50.3 | 0.00 | 283 | 0 |
| WMTC | MPC-EMS, held load | 0.31 | 45.7 | 0.00 | 232 | 0 |
| WMTC | MPC-EMS, load preview† | 0.31 | 44.7 | 0.00 | 229 | 0 |
| WMTC | TD3 + filter | 0.27 ± 0.05 | 48.6 ± 1.8 | 0.00 ± 0.00 | 248 ± 15 | 0 |
| WMTC | TD3 + filter + RTA | 0.29 ± 0.03 | 50.0 ± 2.3 | 0.00 ± 0.00 | 258 ± 6 | 0 |
| FTP-MC1b | Fixed parameters | 0.33 | 26.4 | 0.00 | 311 | 0 |
| FTP-MC1b | SOC rule | 0.33 | 22.4 | 0.00 | 300 | 0 |
| FTP-MC1b | MPC-EMS, held load | 0.34 | 16.9 | 0.00 | 256 | 0 |
| FTP-MC1b | MPC-EMS, load preview† | 0.34 | 15.7 | 0.00 | 244 | 0 |
| FTP-MC1b | TD3 + filter | 0.24 ± 0.06 | 21.1 ± 1.8 | 0.00 ± 0.00 | 262 ± 11 | 0 |
| FTP-MC1b | TD3 + filter + RTA | 0.26 ± 0.04 | 22.5 ± 3.0 | 0.00 ± 0.00 | 267 ± 5 | 0 |
| Long-haul | Fixed parameters | 0.17 | 3.9 | 0.00 | 312 | 0 |
| Long-haul | SOC rule | 0.17 | 3.5 | 0.00 | 309 | 0 |
| Long-haul | MPC-EMS, held load | 0.16 | 1.7 | 0.00 | 264 | 0 |
| Long-haul | MPC-EMS, load preview† | 0.16 | 1.6 | 0.00 | 264 | 0 |
| Long-haul | TD3 + filter | 0.19 ± 0.02 | 3.1 ± 0.4 | 0.00 ± 0.00 | 271 ± 10 | 0 |
| Long-haul | TD3 + filter + RTA | 0.19 ± 0.02 | 3.3 ± 0.6 | 0.00 ± 0.00 | 271 ± 10 | 0 |
