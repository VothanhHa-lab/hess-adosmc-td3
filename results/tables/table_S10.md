**Table S10.** Outer loops at the same RMS Δu budget, US06×1.1 (max abs(e): worst of three seeds).

| Budget | Outer loop | Parameters | max abs(e) (V), λ=100 | max abs(e) (V), λ=250 | max abs(e) (V), λ=800 | RMS Δu (A), λ=100 | RMS Δu (A), λ=250 | RMS Δu (A), λ=800 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| low | DOB-PI | k' = 240 1/s | 3.01 | 1.65 | 0.65 | 0.58 | 0.78 | 1.51 |
| low | A-DO-SMC, scaled layer (submitted) | k' = 240 1/s | 3.01 | 1.65 | 0.65 | 0.58 | 0.78 | 1.51 |
| low | Robust MPC | k' = 240 1/s | 3.06 | 1.66 | 0.65 | 0.58 | 0.78 | 1.50 |
| low | DO-ASMC | eps_s = 0.125 V; gamma = 3000 1/s²; scaled layer | 3.01 | 1.65 | 0.65 | 0.58 | 0.78 | 1.51 |
| low | Adaptive gain, no saturation | phi0 = 3 V | 1.07 | 0.90 | 0.58 | 0.56 | 0.72 | 1.43 |
| low | DOB-AG, fixed layer | phi0 = 3 V | 1.07 | 0.90 | 0.58 | 0.56 | 0.72 | 1.43 |
| high | DOB-PI | k' = 1000 1/s | 0.83 | 0.54 | 0.33 | 1.59 | 1.78 | 2.49 |
| high | A-DO-SMC, scaled layer (submitted) | k' = 1125 1/s | 0.75 | 0.50 | 0.34 | 1.74 | 1.93 | 2.64 |
| high | Robust MPC | k' = 1125 1/s | 0.78 | 0.50 | 0.34 | 1.71 | 1.91 | 2.62 |
| high | DO-ASMC | eps_s = 0.25 V; gamma = 1000 1/s²; phi0 = 2 V | 0.49 | 0.47 | 0.48 | 3.75 | 1.83 | 1.62 |
| high | Adaptive gain, no saturation | phi0 = 0.7 V | 0.63 | 0.37 | 0.33 | 1.54 | 1.56 | 2.23 |
| high | DOB-AG, fixed layer | phi0 = 0.7 V | 0.45 | 0.38 | 0.33 | 1.53 | 1.56 | 2.22 |
