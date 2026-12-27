function r = run_cycle(cycle, c, lam, scale, noisy, seg_s, t_end, cond_int)
% RUN_CYCLE  Run a whole cycle in segments; the end state of each segment is saved so that an interrupted run can continue.
%   r = run_cycle('us06', 10, 150)             1.75 V layer, lambda = 150, no noise, 20 s segments
%   r = run_cycle('us06', 2, 250, 1.1, true)   DOB-PI, load x1.1, with noise
%   c: 1 PI, 2 DOB-PI, 3 DO-SMC ks=120, 4 scaled layer (release V1.0), 5 DO-SMC ks=2600, 6 DO-SMC ks=1200,
%      7, 8, 9, 10: see law_params
%   cond_int (optional): 1 = conditional integration. Default 1 for c = 4 and c >= 7, 0 for the others.
%   No adaptive tier 2 here: tau_b, vsc_ref and lambda stay fixed.
%   cycle: 'us06' | 'wltc_high_3b' | 'wltc_extrahigh_3'.  t_end (s): optional, for a short trial.
%   MATLAB generates its own noise, different from the Python sequence, so compare metrics only, not single samples.
if nargin < 4 || isempty(scale), scale = 1; end
if nargin < 5 || isempty(noisy), noisy = false; end
if nargin < 6 || isempty(seg_s), seg_s = 20; end
if abs(seg_s*100 - round(seg_s*100)) > 1e-9, error('seg_s must be a multiple of 0.01 s'); end
here = fileparts(mfilename('fullpath')); addpath(here);
res = fullfile(here, 'results'); if ~exist(res, 'dir'), mkdir(res); end
[mdl, sig] = hess_model();
C = load(fullfile(here, 'data', ['cycle_' cycle '.mat']));
P = hess_params(); P.lam = lam; P.load_scale = scale; P = law_params(P, c);
if nargin < 8 || isempty(cond_int), cond_int = P.cond_int; end
P.cond_int = cond_int;
THETA = [0 P.taub P.vsc_ref P.lam; 1e6 P.taub P.vsc_ref P.lam];
if ~noisy, P.sig_v = 0; P.sig_i = 0; end
T = C.T; if nargin >= 7 && ~isempty(t_end), T = min(T, t_end); end
[~, S] = log_names();
f = fullfile(res, sprintf('cycle_%s_x%g_c%d_lam%d_n%d_ci%d_T%g.mat', cycle, scale, c, lam, noisy, cond_int, T));
tab = [(0:numel(C.P_load)-1)' * C.dt, C.P_load(:)];
r = struct('sig', -1);
if exist(f, 'file'), r = load(f); end
if r.sig ~= sig                                          % not run yet, or the model has changed
  r = struct('sig', sig, 'k', 0, 'IC', cold_start(P), 'log', [], 'matlab_version', version);
end
ntot = round(T / P.Ts); nseg = round(seg_s / P.Ts);
while r.k < ntot
  n = min(nseg, ntot - r.k); t0 = r.k * P.Ts;
  i0 = floor(t0/C.dt + 1e-6) + 1; i1 = min(size(tab,1), i0 + ceil(n*P.Ts/C.dt) + 1);
  LOAD = [tab(i0:i1,1) - tab(i0,1), tab(i0:i1,2)];
  if noisy
    rng(1000 + round(r.k / nseg), 'twister'); NOISE = [noise_time(n+1, P.Ts), randn(n+1, 5)];
  else
    NOISE = [0 zeros(1,5); n*P.Ts zeros(1,5)];
  end
  out = hess_sim(mdl, P, r.IC, LOAD, NOISE, THETA, n*P.Ts, 100);
  X = out.hess_state(end,:);
  for i = 1:numel(S), r.IC.(S{i}) = X(i); end
  m = floor((n-1)/100) + 1;      % 5 ms log, metrics still use every 50 us sample; the last sample belongs to the next segment
  r.log = [r.log; single([t0 + (0:m-1)'*100*P.Ts, out.hess_log(1:m,:)])];
  r.k = r.k + n;
  save(f, '-struct', 'r');
  fprintf('%s c%d lam=%g: %.0f / %.0f s, max|e| = %.4f V\n', cycle, c, lam, r.k*P.Ts, T, r.IC.emax);
  if abs(r.IC.vdc - P.vref) > 0.5*P.vref || ~isfinite(r.IC.vdc), error('DC-bus voltage outside the simulated range'); end
end
r.max_dev_V = r.IC.emax; r.rms_e_V = sqrt(r.IC.sum_e2 / r.k); r.ib_rms_A = sqrt(r.IC.sum_ib2 / r.k);
r.sat_frac = r.IC.n_sat / r.k; r.n_outside = r.IC.n_out; if P.ctrl_id < 3, r.n_outside = NaN; end
save(f, '-struct', 'r');
fprintf('RESULT  max|e| = %.5f V, rms = %.5f V, ib_rms = %.3f A, saturated = %.4f %%, samples outside the layer = %g\n', ...
  r.max_dev_V, r.rms_e_V, r.ib_rms_A, 100*r.sat_frac, r.n_outside);
fprintf('Compare with data/python_cycle_reference.csv (noise = none or seed101).\n');
end

function IC = cold_start(P)
[~, S] = log_names(); IC = struct();
for i = 1:numel(S), IC.(S{i}) = 0; end
ocv0 = P.ocv_nom + P.ocv_slope*(P.soc0 - P.soc_ref);
IC.vdc = P.vref; IC.vC = P.vsc0; IC.soc = P.soc0;
IC.lam_prev = P.lam;
IC.db = 1 - ocv0/P.vref; IC.dsc = 1 - P.vsc0/P.vref;
end
