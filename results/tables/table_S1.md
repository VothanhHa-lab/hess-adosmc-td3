**Table S1.** Voltage loop in the submitted version (λ = 250 1/s, mean of seeds 101-103).

| Outer loop | US06: max abs(e) (V) | US06: RMS e (V) | US06×1.1: max abs(e) (V) | US06×1.1: RMS e (V) | WLTC extra-high×1.2: max abs(e) (V) | WLTC extra-high×1.2: RMS e (V) | Update time (μs) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PI (same small-signal poles) | 8.47 | 0.628 | 9.30 | 0.690 | 0.63 | 0.090 | 0.15 |
| DO-SMC, low gain (120 V/s) | 6.95 | 0.367 | 7.75 | 0.421 | 0.18 | 0.033 | 0.15 |
| DO-SMC, high gain (1200 V/s) | 1.48 | 0.043 | 1.63 | 0.045 | 0.18 | 0.033 | 0.15 |
| Robust MPC (offset-free, N = 20) | 1.48 | 0.043 | 1.63 | 0.045 | 0.18 | 0.034 | 0.70 |
| A-DO-SMC, scaled layer (submitted) | 1.48 | 0.043 | 1.63 | 0.045 | 0.18 | 0.033 | 0.13 |
