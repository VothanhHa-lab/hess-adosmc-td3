function R = run_case(win, c, lam)
% RUN_CASE  Run one 3 s case, save results/sim_<win>_c<c>_lam<lam>.mat and return the result. Finished cases are read back.
%   R.vdc: every 50 us sample. R.log: 29 signals every 0.5 ms, columns as in log_names(). R.t0: start time (s).
%   R.s: metrics computed on every 50 us sample of the 3 s.
here = fileparts(mfilename('fullpath')); addpath(here);
res = fullfile(here, 'results'); if ~exist(res, 'dir'), mkdir(res); end
[mdl, sig] = hess_model();
f = fullfile(res, sprintf('sim_%s_c%d_lam%d.mat', win, c, lam));
if exist(f, 'file')
  R = load(f); if R.sig == sig, return; end          % model unchanged: reuse
end
[P, IC, LOAD, NOISE, THETA, T_STOP, REF] = hess_window_case(win, c, lam);
out = hess_sim(mdl, P, IC, LOAD, NOISE, THETA, T_STOP, 1);
[L, S] = log_names(); n = numel(REF.vdc); Y = out.hess_log(1:n, :); X = out.hess_state(end, :);
g = @(k) Y(:, strcmp(L, k));
R = struct(); R.sig = sig; R.t0 = REF.t0; R.dt_log = 10*P.Ts; R.vdc = g('vdc'); R.log = Y(1:10:end, :);
s = struct();
s.max_dev_V = max(abs(R.vdc - P.vref)); s.max_dev_python_V = max(abs(REF.vdc - P.vref));
s.rms_e_V = sqrt(mean((R.vdc - P.vref).^2)); s.rms_e_python_V = sqrt(mean((REF.vdc - P.vref).^2)); s.min_vdc_V = min(R.vdc);
s.max_abs_diff_V = max(abs(R.vdc - REF.vdc));        % Simulink minus Python, sample by sample
s.n_sat = X(strcmp(S, 'n_sat')); s.n_sat_python = REF.n_sat; s.n_samples = n;
s.n_outside = X(strcmp(S, 'n_out')); s.n_outside_python = REF.n_out;
s.min_reach_ratio = min(g('reach_ratio')); s.max_s_over_phi = max(abs(g('s')) ./ g('phi'));
s.rms_du_A = sqrt(mean(diff(g('u')).^2));             % change of the current command between two consecutive 50 us samples
s.max_Dtil_true = max(abs(g('D_true') - g('Dhat'))); s.max_level = max(g('level'));
if P.ctrl_id < 3                                       % PI, DOB-PI: no boundary layer
  s.n_outside = NaN; s.n_outside_python = NaN; s.min_reach_ratio = NaN; s.max_s_over_phi = NaN;
end
if P.ctrl_id == 1, s.max_Dtil_true = NaN; end
R.s = s; R.P = P; R.matlab_version = version; R.run_date = datestr(now, 31); %#ok<TNOW1,DATST>
save(f, '-struct', 'R');
end
