**Table S30.** Parameters of the plant with the small storage (configs/reduced_storage.yaml).

| Quantity | Value |
| --- | --- |
| Vehicle mass; rotating mass fraction | 1,600 kg; 0.05 |
| Drag coefficient; frontal area; rolling resistance coefficient; air density | 0.28; 2.3 m²; 0.009; 1.2 kg/m³ |
| Drivetrain efficiency in traction / braking; share of braking energy recovered; auxiliary load | 0.90 / 0.80; 0.70; 1 kW |
| Maximum traction / regenerative braking power | 60 kW / 30 kW |
| Battery: capacity; OCV at SOC 0.7; slope of OCV; R_0 | 40 Ah; 300 V; 25 V per unit SOC; 80 mΩ |
| Supercapacitor: C_sc; R_esr; voltage range; initial voltage | 120 F; 10 mΩ; 150–300 V; 250 V |
| Current limits I_b,max, I_sc,max | 80 A, 180 A |
| v_dc*, C_dc, L_b, L_sc | 400 V, 2.2 mF, 1.5 mH, 1.0 mH |
| Converter resistances r_b, r_sc | 30 mΩ, 20 mΩ |
| Nominal λ; c_v; k' | 250 1/s; 100 1/s; 240 1/s |
| Fixed supervisor τ_b, v_sc,ref; k_E, P_rec,max | 0.2 s, 250 V; 0.02 1/s, 5 kW |
| Filter box: τ_b; v_sc,ref; λ | 0.05–5 s; 200–290 V; 100–800 1/s |
| Filter rate limits per decision: ln τ_b; v_sc,ref; λ | 0.2; 5 V; 50 1/s |
| Reserve energy E_res of filter v2 | 235 kJ |
