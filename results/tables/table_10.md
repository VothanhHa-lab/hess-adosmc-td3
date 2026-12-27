**Table 10.** Three cycles run once after the design freeze, load ×1.0. TD3: mean ± standard deviation over ten agents, 95 % bootstrap intervals over agents.

| Metric | LA92 | SC03 | NYCC |
| --- | ---: | ---: | ---: |
| max abs(e) (V), DOB-AG, proposed | 0.776 (0.804) | 0.383 (0.404) | 0.336 (0.389) |
| max abs(e) (V), DOB-PI | 1.436 (1.459) | 0.786 (0.800) | 0.408 (0.453) |
| max abs(e) (V), DOB-PI, second-order observer | 1.049 (1.066) | 0.588 (0.607) | 0.327 (0.390) |
| RMS battery current (A), fixed parameters | 48.60 | 38.54 | 21.81 |
| RMS battery current (A), SOC rule | 40.34 | 33.30 | 14.02 |
| RMS battery current (A), MPC-EMS, held load | 35.81 | 25.31 | 10.76 |
| RMS battery current (A), TD3 + filter | 39.47 ± 2.96 | 30.90 ± 2.23 | 15.44 ± 2.45 |
| TD3 + filter vs. fixed parameters | −18.8 % [−22.1; −15.0] | −19.8 % [−23.2; −16.4] | −29.2 % [−35.5; −22.2] |
| TD3 + filter vs. SOC rule | −2.2 % [−6.1; +2.4] | −7.2 % [−11.1; −3.2] | +10.2 % [+0.3; +20.9] |
| TD3 + filter vs. MPC-EMS | +10.2 % [+5.8; +15.4] | +22.1 % [+17.0; +27.3] | +43.6 % [+30.7; +57.6] |
| RMS battery current (A), TD3 + filter + switch | 41.89 ± 2.95 | 32.28 ± 3.07 | 17.59 ± 2.94 |
| TD3 + filter + switch vs. fixed parameters | −13.8 % [−17.3; −10.4] | −16.2 % [−21.0; −11.8] | −19.4 % [−27.6; −11.9] |
| TD3 + filter + switch vs. SOC rule | +3.8 % [−0.4; +8.0] | −3.1 % [−8.6; +2.1] | +25.4 % [+12.6; +37.0] |
| TD3 + filter + switch vs. MPC-EMS | +17.0 % [+12.2; +21.6] | +27.5 % [+20.3; +34.4] | +63.5 % [+46.7; +78.6] |
| Failed runs, TD3 + filter: without / with the switch | 0/30; 0/30 | 0/30; 0/30 | 0/30; 0/30 |
