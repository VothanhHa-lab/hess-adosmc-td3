% STUDY_REACHING  Check of the reaching condition and Assumption 1: proposed law (law_proposed), 4 (scaled layer), 5; lambda = 100, 250, 800; without / with noise.
%   Boundary layer phi = ks/k', k' = P.ks/P.phi. The trajectory stays in the layer while the reaching margin exceeds the shrink rate of the layer:
%       M(t) = ks - |D~| - (ks - k_min)/(k'*tau_env) > 0
%   With ks = k_min + beta*eps this is equivalent to Assumption 1:
%       |D~| <= beta_t*eps + delta, 0 <= delta < k_min, beta_t = beta*(1 - 1/(k'*tau_env)).
%   delta* = max(|D~| - beta_t*eps) = k_min - min M. Fixed layer (proposed law, 5): phi is constant, so M = ks - |D~| and delta* is not defined.
%   D~ = D_true - Dhat, D_true = dvdc/dt - u/C (same as the index of the Python code, including the noise in u and the one-sample delay).
%   Sufficient condition: ks/|D~| >= beta/beta_t = 12/11. A case whose smallest ratio (every 50 us sample) is below this value is run again,
%   logged at every 50 us sample, and the samples with M <= 0 are counted directly.
%   This is a numerical check on a finite number of 3 s runs, NOT a proof of Assumption 1.
here = fileparts(which('study_reaching')); addpath(here);
res = fullfile(here, 'results'); if ~exist(res, 'dir'), mkdir(res); end
wins = {'N1','W1'}; noise = {'off','on'}; cp = law_proposed(); ln = law_nominal(cp); cs = [cp 4 5]; lams = [100 250 800];
L = log_names(); col = @(Y, k) Y(:, strcmp(L, k));
K = struct(); body = '';
for iw = 1:2, for c = cs
 lc = lams; if c == cp && ~any(lams == ln), lc(4) = ln; end      % add the nominal lambda of the proposed law
 for il = 1:numel(lc)
  lam = lc(il); R = run_case(wins{iw}, c, lam); s = R.s; P = R.P; Y = R.log;
  kp = P.ks/P.phi; ad = double(c == 4);
  Dt = abs(col(Y,'D_true') - col(Y,'Dhat')); ks = col(Y,'ks'); ep = col(Y,'Dtil_env'); ph = col(Y,'phi');
  co = ad*(ks - P.k_min)/(kp*P.tau_env);                  % upper bound of the shrink rate -dphi/dt (V/s)
  M = ks - Dt - co; [Mmin, im] = min(M);
  [rlog, ir] = min(ks ./ Dt);
  co_do = max(0, max(-diff(ph))/R.dt_log);                % measured shrink rate, difference over 0.5 ms
  dstar = NaN; if ad, dstar = P.k_min - Mmin; end
  sp = abs(col(Y,'s'))./ph;
  % conclusion on every 50 us sample
  bt = P.beta*(1 - 1/(kp*P.tau_env)); nv = 0; Mf = NaN; how = 'ratio_all_samples';
  if (ad && s.min_reach_ratio < P.beta/bt) || (c >= 7 && s.min_reach_ratio <= 1)
    [mdl, ~] = hess_model(); [Pf, IC, LOAD, NOISE, THETA, T_STOP, REF] = hess_window_case(wins{iw}, c, lam);
    o = hess_sim(mdl, Pf, IC, LOAD, NOISE, THETA, T_STOP, 1); Yf = o.hess_log(1:numel(REF.vdc), :);
    ksf = col(Yf,'ks'); Mv = ksf - abs(col(Yf,'D_true') - col(Yf,'Dhat')) - ad*(ksf - P.k_min)/(kp*P.tau_env);
    Mf = min(Mv); nv = sum(Mv <= 0); how = 'direct_all_samples';
  elseif ~ad
    nv = NaN; if s.min_reach_ratio > 1, nv = 0; end
  end
  body = [body, sprintf('%s,%s,%s,%d,%.3f,%.3f,%.3f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.3f,%.4f,%.4f,%.3f,%g,%s,%g,%s\n', ...
    wins{iw}, noise{iw}, ctrl_name(c), lam, s.max_Dtil_true, max(ep), median(ep), ep(ir)/Dt(ir), s.min_reach_ratio, rlog, ...
    s.max_s_over_phi, min(ph), max(ph), co_do, max(co), Mmin, dstar, sp(im), R.t0 + (im-1)*R.dt_log, Mf, nv, how, s.n_outside, R.matlab_version)]; %#ok<AGROW>
  fprintf('%s noise %-3s %-20s lam=%3d  min ks/|D~| = %.4f, min M (0,5 ms) = %.1f V/s, min M (50 us) = %.1f, violating samples = %g\n', ...
    wins{iw}, noise{iw}, ctrl_name(c), lam, s.min_reach_ratio, Mmin, Mf, nv);
  k = sprintf('%s_c%d', wins{iw}, c);
  K.(k).r(il) = s.min_reach_ratio; K.(k).D(il) = s.max_Dtil_true; K.(k).e(il) = median(ep); K.(k).M(il) = min([Mmin Mf]);
  if c == cp && lam == ln, G.(wins{iw}) = R; end
end, end, end
fid = fopen(fullfile(res, 'study_reaching.csv'), 'w');
fprintf(fid, '# All 50 us samples: max_abs_Dtil_true; min_ratio_ks_Dtil_50us; max_abs_s_over_phi; n_outside; margin_min_50us (only where re-run); n_violations_50us.\n');
fprintf(fid, '# Decimated 0.5 ms log: every other computed quantity (fast noise peaks between logged samples are missed).\n');
fprintf(fid, '# margin M = ks - |D~| - (ks - k_min)/(k''*tau_env); delta_star = max(|D~| - beta_t*eps) = k_min - min M; Assumption 1 needs delta_star < k_min = %g V/s.\n', P.k_min);
fprintf(fid, '# Fixed layer (A-DO-SMC fixed layer, DO-SMC): phi constant, so M = ks - |D~|. For DO-SMC the estimate eps is computed but not used by the controller.\n');
fprintf(fid, '# how_checked: ratio_all_samples = follows from min ratio >= beta/beta_t = %.4f (scaled layer) or > 1 (fixed layer); NaN violations = not settled; direct_all_samples = M counted at every 50 us sample.\n', P.beta/(P.beta*(1-1/(kp*P.tau_env))));
fprintf(fid, '# Finite numerical check on 3 s windows, not a proof of Assumption 1.\n');
fprintf(fid, ['window,noise,controller,lambda_1ps,max_abs_Dtil_true_Vps,max_estimate_eps_Vps,median_estimate_eps_Vps,estimate_over_true_at_min_ratio,min_ratio_ks_Dtil_50us,min_ratio_ks_Dtil_log,' ...
  'max_abs_s_over_phi,phi_min_V,phi_max_V,max_shrink_rate_measured_Vps,max_shrink_rate_bound_Vps,margin_min_log_Vps,delta_star_log_Vps,s_over_phi_at_min_margin,t_min_margin_s,margin_min_50us_Vps,n_violations_50us,how_checked,n_outside,matlab_version\n%s'], body);
fclose(fid); fprintf('Wrote results/study_reaching.csv\n');

%---------------- Figure 1: proposed law, nominal lambda, left column without noise, right column with noise
fs = {'FontName','Times New Roman','FontSize',9}; gr = [0.45 0.45 0.45];
f1 = figure('Units','centimeters','Position',[2 2 17 16],'Color','w'); tag = 'abcdef';
for j = 1:2
  R = G.(wins{j}); Y = R.log; t = R.t0 + (0:size(Y,1)-1)'*R.dt_log; P = R.P;
  Dt = abs(col(Y,'D_true') - col(Y,'Dhat')); ks = col(Y,'ks'); ph = col(Y,'phi');
  for i = 1:3
    ax = subplot(3, 2, 2*(i-1)+j); hold(ax, 'on');
    if i == 1
      h = [plot(ax, t, Dt, '-', 'Color', gr, 'LineWidth', 1.5), plot(ax, t, col(Y,'Dtil_env'), 'k--', 'LineWidth', 1.5)];
      lg = {'true |D - D_{hat}|','estimate \epsilon'}; yl = 'Observer error (V/s)'; ylim(ax, [0 2400]);
    elseif i == 2
      h = [plot(ax, t, ks./max(Dt,1e-9), '-', 'Color', gr, 'LineWidth', 1.5), plot(ax, t([1 end]), [1 1], 'k--', 'LineWidth', 1.5)];
      set(ax, 'YScale', 'log'); ylim(ax, [0.5 1e7]); set(ax, 'YTick', [1 100 1e4 1e6]);
      lg = {'k_s / |D - D_{hat}|','reaching limit 1'}; yl = 'Reaching ratio (-)';
    else
      h = [plot(ax, t, col(Y,'s'), '-', 'Color', gr, 'LineWidth', 1.5), plot(ax, t, ph, 'k--', 'LineWidth', 1.5)];
      plot(ax, t, -ph, 'k--', 'LineWidth', 1.5);
      lg = {'s','\pm\phi_0'}; yl = 's, \phi_0 (V)'; ylim(ax, [-3 6]);
    end
    xlim(ax, t([1 end])); grid(ax, 'on'); box(ax, 'on'); set(ax, fs{:}, 'GridAlpha', 0.15, 'YMinorGrid', 'off');
    ylabel(ax, yl); if i == 3, xlabel(ax, 'Time (s)'); end
    title(ax, sprintf('(%s) Noise %s', tag(2*(i-1)+j), noise{j}), 'FontWeight', 'normal', fs{:});
    legend(ax, h, lg, 'Location', 'northeast', 'FontSize', 8);
  end
end
exportgraphics(f1, fullfile(res, 'fig_reaching_proposed.pdf'), 'ContentType', 'vector');
exportgraphics(f1, fullfile(res, 'fig_reaching_proposed.tif'), 'Resolution', 600);

%---------------- Figure 2: against lambda
f2 = figure('Units','centimeters','Position',[2 2 17 13],'Color','w');
q = {'D','e','r','M'}; yl = {'Max |D - D_{hat}| (V/s)','Median estimate \epsilon (V/s)','Min k_s / |D - D_{hat}| (-)','Min margin M (V/s)'};
st = {'o-','d-','s--'; '^-.','x-.','v:'}; co3 = {[0.55 0 0.55],[0.45 0.45 0.45],[0 0.45 0.25]};   % rows: without noise, with noise; columns: proposed law, 4, 5
for i = 1:4
  ax = axes('Position', [0.10 + 0.49*mod(i-1,2), 0.53 - 0.44*floor((i-1)/2), 0.37, 0.31]); hold(ax, 'on'); h = []; lg = {};
  for a = 1:2, for b = 1:3
    if b == 3 && i <= 2, continue; end                    % (a),(b): DO-SMC omitted for readability
    h(end+1) = plot(ax, 1:3, K.(sprintf('%s_c%d', wins{a}, cs(b))).(q{i})(1:3), st{a,b}, 'Color', co3{b}, 'LineWidth', 1.5, 'MarkerSize', 5); %#ok<SAGROW>
    lg{end+1} = sprintf('%s, noise %s', ctrl_name(cs(b)), noise{a}); %#ok<SAGROW>
  end, end
  if i == 3, set(ax, 'YScale', 'log'); ylim(ax, [0.8 15]); set(ax, 'YTick', [1 2 5 10]); plot(ax, [0.8 3.2], [1 1], '-', 'Color', gr, 'LineWidth', 1.5); end
  if i == 4, ylim(ax, [-300 3000]); plot(ax, [0.8 3.2], [0 0], '-', 'Color', gr, 'LineWidth', 1.5); end
  if i <= 2, yy = ylim(ax); ylim(ax, [0 1.1*yy(2)]); end
  xlim(ax, [0.8 3.2]); set(ax, 'XTick', 1:3, 'XTickLabel', {'100','250','800'}); grid(ax, 'on'); box(ax, 'on');
  set(ax, fs{:}, 'GridAlpha', 0.15, 'YMinorGrid', 'off'); if i > 2, xlabel(ax, 'Observer gain \lambda (s^{-1})'); end; ylabel(ax, yl{i});
  title(ax, sprintf('(%s)', tag(i)), 'FontWeight', 'normal', fs{:});
  if i == 4, hl = legend(h, lg, 'Orientation','horizontal', 'NumColumns',3); set(hl, 'FontSize',7, 'Box','off', 'Units','normalized', 'Position',[0.05 0.91 0.9 0.06]); end
end
exportgraphics(f2, fullfile(res, 'fig_reaching_lambda.pdf'), 'ContentType', 'vector');
exportgraphics(f2, fullfile(res, 'fig_reaching_lambda.tif'), 'Resolution', 600);
