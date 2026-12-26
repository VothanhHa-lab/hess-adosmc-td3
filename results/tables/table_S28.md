**Table S28.** Check of Assumption 1 and Proposition A1 on the three new cycles.

| Supervisor | Measurement noise | Runs | Runs violating (29) | Violating samples | r_min | Largest Ω (V) | Largest abs(e) (V) | Smallest bound on abs(e) (V) | Proposition A1 holds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed parameters | no | 6 | 2 | 70 | 0.887 | 0.0628 | 0.780 | 3.50 | 6/6 |
| Fixed parameters | yes | 18 | 8 | 45 | 0.829 | 0.0103 | 0.880 | 4.54 | 18/18 |
| TD3 + filter | no | 60 | 18 | 535 | 0.682 | 0.0678 | 0.768 | 3.50 | 60/60 |
| TD3 + filter | yes | 180 | 172 | 5756 | 0.747 | 0.0128 | 0.899 | 4.54 | 180/180 |
