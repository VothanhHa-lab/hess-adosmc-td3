**Table S29.** Controller gains, computed from configs/nominal.yaml.

| Quantity | Value |
| --- | --- |
| Inner current-loop bandwidth w_ci | 5026.5 rad/s (2π × 800 Hz) |
| Battery current loop: K_p = L_b w_ci; K_i = K_p w_ci / 5 | 1.005 V/A; 1,011 V/(A·s) |
| Supercapacitor current loop: K_p = L_sc w_ci; K_i = K_p w_ci / 5 | 0.251 V/A; 253 V/(A·s) |
| Duty ratio limits | 0–0.95 |
| DOB-AG: λ; c_v; phi0; k_min; β | 150 1/s; 100 1/s; 1.75 V; 120 V/s; 1.5 |
| DOB-AG: τ_f; τ_env | 2 ms; 50 ms |
| PI: K_P = C_dc (c_v + k'); K_I = C_dc c_v k' | 1.598 A/V; 112.8 A/(V·s) |
| MPC: horizon; Q; R | 20 samples; diag(6.76e+04, 5.76e+08); 1 |
| MPC: gain on (e, ξ) of the unconstrained controller | [338.3, 23,797] |
| MPC: constraint tightening at the last stage | 571 V/s (2.68 A) |
| Allocation: τ_b; v_sc,ref; k_E; P_rec,max | 0.2 s; 312.5 V; 0.02 1/s; 12 kW |
