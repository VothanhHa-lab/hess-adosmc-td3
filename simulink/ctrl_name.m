function s = ctrl_name(c)
n = {'PI','DOB-PI','DO-SMC (k_s = 120)','A-DO-SMC (scaled layer)','DO-SMC (k_s = 2600)','DO-SMC (k_s = 1200)', ...
  'A-DO-SMC (3 V layer)','A-DO-SMC (1.5 V, adaptive \lambda)','A-DO-SMC (1.5 V, filtered \lambda)','A-DO-SMC (1.75 V layer)'}; s = n{c};
if c == law_proposed(), s = 'A-DO-SMC (proposed)'; end
end
