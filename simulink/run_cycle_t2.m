function r = run_cycle_t2(sup, scale, noisy, cycle, seg_s, t_end, c)
% RUN_CYCLE_T2  Run a whole cycle with the tier-2 supervisor COMPUTED in Simulink (HESS_R1_T2.slx).
%   r = run_cycle_t2('td3_33')                 TD3 seed 33, filter v2, US06 x1.0, no noise
%   r = run_cycle_t2('mpcv', 1.1)              MPC-EMS with load preview, US06 x1.1
%   c    : tier-1 law, default law_proposed, initial lambda from law_nominal; 4 = release V1.0
%          TD3: c = 10 (final law) uses the networks retrained with the final law, other laws use the old networks (trained with the law of release V1.0).
%   sup  : 'fixed' | 'rule' | 'td3_11','td3_22',..,'td3_110' (filter v2, 10 seeds with c = 10, seeds 11/22/33 with other laws) | 'td3nf_11'.. (no filter) | 'td3v1_11'.. (filter v1)
%          'mpcp' (MPC-EMS, held load) | 'mpcv' (MPC-EMS with load preview: non-causal, a reference only)
%   The TD3 networks were trained in Python (data/tier2.mat); only their decisions are computed here, they are NOT retrained.
%   The closed loop with TD3 is very sensitive: differences of 1e-13 already separate the parameter trajectories. Compare whole-cycle metrics, not single samples.
%   If interrupted, repeat the same command: it continues from the last saved segment.
if nargin < 2 || isempty(scale), scale = 1; end
if nargin < 3 || isempty(noisy), noisy = false; end
if nargin < 4 || isempty(cycle), cycle = 'us06'; end
if nargin < 5 || isempty(seg_s), seg_s = 20; end
if nargin < 7 || isempty(c), c = law_proposed(); end
if abs(seg_s*10 - round(seg_s*10)) > 1e-9, error('seg_s must be a multiple of 0.1 s'); end
here = fileparts(mfilename('fullpath')); addpath(here);
res = fullfile(here, 'results'); if ~exist(res, 'dir'), mkdir(res); end
[mdl, sig] = hess_model('HESS_R1_T2');
C = load(fullfile(here, 'data', ['cycle_' cycle '.mat']));
P = hess_params(); P = law_params(P, c); P.load_scale = scale;
P.lam = law_nominal(c);
[P.t2_kind, P.t2_agent] = sup_id(sup, c);
if ~noisy, P.sig_v = 0; P.sig_i = 0; end
T = C.T; if nargin >= 6 && ~isempty(t_end), T = min(T, t_end); end
[~, S] = log_names();
f = fullfile(res, sprintf('t2_%s_x%g_%s_c%d_n%d_T%g.mat', cycle, scale, sup, c, noisy, T));
if P.t2_kind == 3 && c == 10, f = strrep(f, '_n', sprintf('_a%d_n', P.t2_agent)); end   % new networks: separate file name, so that results of the old networks are not read by mistake
tab = [(0:numel(C.P_load)-1)' * C.dt, C.P_load(:)];
r = struct('sig', -1);
if exist(f, 'file'), r = load(f); end
if r.sig ~= sig
  IC = struct(); for i = 1:numel(S), IC.(S{i}) = 0; end
  IC.vdc = P.vref; IC.vC = P.vsc0; IC.soc = P.soc0; IC.lam_prev = P.lam;
  IC.db = 1 - (P.ocv_nom + P.ocv_slope*(P.soc0 - P.soc_ref))/P.vref; IC.dsc = 1 - P.vsc0/P.vref;
  IC.t2 = [P.taub; P.vsc_ref; P.lam; -1; zeros(53,1)];       % -1: first decision
  r = struct('sig', sig, 'k', 0, 'IC', IC, 'log', [], 'matlab_version', version);
end
ntot = round(T/P.Ts); nseg = round(seg_s/P.Ts);
while r.k < ntot
  n = min(nseg, ntot - r.k); t0 = r.k*P.Ts;
  i0 = floor(t0/C.dt + 1e-6) + 1; i1 = min(size(tab,1), i0 + ceil(n*P.Ts/C.dt) + 1);
  LOAD = [tab(i0:i1,1) - tab(i0,1), tab(i0:i1,2)];
  td = (0:round(n*P.Ts/0.1))'*0.1;                           % load preview of 20 points, used only by MPC-EMS 'mpcv'
  q = min(t0 + td + 0.1*(0:19), tab(end,1));
  PREVIEW = [max(td - 0.05, 0), reshape(scale*interp1(tab(:,1), tab(:,2), q(:)), size(q))];
  if noisy
    rng(1000 + round(r.k/nseg), 'twister'); NOISE = [noise_time(n+1, P.Ts), randn(n+1, 5)];
  else
    NOISE = [0 zeros(1,5); n*P.Ts zeros(1,5)];
  end
  THETA = [0 P.taub P.vsc_ref P.lam; 1e6 P.taub P.vsc_ref P.lam];   % not used in HESS_R1_T2
  out = hess_sim(mdl, P, r.IC, LOAD, NOISE, THETA, n*P.Ts, 100, PREVIEW);
  X = out.hess_state(end,:); for i = 1:numel(S), r.IC.(S{i}) = X(i); end
  r.IC.t2 = reshape(out.hess_t2(end,:), [], 1);
  m = floor((n-1)/100) + 1;                                   % 5 ms log, metrics still use every 50 us sample
  r.log = [r.log; single([t0 + (0:m-1)'*100*P.Ts, out.hess_log(1:m,:)])];
  r.k = r.k + n; save(f, '-struct', 'r');
  fprintf('%s x%g %s: %.0f / %.0f s, max|e| = %.4f V, theta = [%.4f s, %.2f V, %.1f 1/s]\n', cycle, scale, sup, r.k*P.Ts, T, r.IC.emax, r.IC.t2(1:3));
  if abs(r.IC.vdc - P.vref) > 0.5*P.vref || ~isfinite(r.IC.vdc), error('DC-bus voltage outside the simulated range'); end
end
L = log_names(); vC = r.log(:, 1 + find(strcmp(L, 'vC')));
r.max_dev_V = r.IC.emax; r.rms_e_V = sqrt(r.IC.sum_e2/r.k); r.ib_rms_A = sqrt(r.IC.sum_ib2/r.k);
r.sat_frac = r.IC.n_sat/r.k; r.n_outside = r.IC.n_out; r.vsc_final_V = r.IC.vC;
r.vsc_min_V = double(min(vC));      % from the 5 ms log
save(f, '-struct', 'r');
fprintf('RESULT %s x%g c=%d: max|e| = %.4f V, rms = %.5f V, ib_rms = %.3f A, saturated = %.4f %%, vC min = %.2f V\n', ...
  sup, scale, c, r.max_dev_V, r.rms_e_V, r.ib_rms_A, 100*r.sat_frac, r.vsc_min_V);
end

function [kind, agent] = sup_id(s, c)
agent = 1; b = {'fixed',1; 'rule',2; 'mpcp',4; 'mpcv',5};
k = find(strcmp(b(:,1), s));
if ~isempty(k), kind = b{k,2}; return; end
kind = 3; q = regexp(s, '^(td3|td3nf|td3v1)_(\d+)$', 'tokens', 'once');
if ~isempty(q)
  j = str2double(q{2})/11; g = find(strcmp(q{1}, {'td3','td3nf','td3v1'}));      % j: position of seed 11, 22, ...
  if c == 10, n = [10 3 3]; b0 = [9 19 22]; else, n = [3 3 3]; b0 = [0 3 6]; end
  if j == round(j) && j >= 1 && j <= n(g), agent = b0(g) + j; return; end
end
error('No supervisor %s for law c = %d', s, c);
end
