function T = study_controllers(wins, lams)
% STUDY_CONTROLLERS  Separate the contribution of the sliding term.
%   study_controllers               W1, W2 (with measurement noise) x lambda = 250, 100, 800 x 7 controllers = 42 cases of 3 s
%   study_controllers({'W1'}, 250)  only a part
%   If interrupted, call it again: finished cases are read from results/.
%   c: 1 PI, 2 DOB-PI, 3 DO-SMC ks=120, 4 scaled layer, 5 DO-SMC ks=2600 (sized over the whole lambda range)
%   Writes results/study_controllers.csv, fig_study_controllers.pdf/.tif (every controller) and
%   fig_proposed_vs_submitted.pdf/.tif (proposed law, 3 V variant, scaled layer and DOB-PI, enlarged around the |e| peak of the scaled-layer law).
%   NOTE: each case starts from the state of that same controller in the whole-cycle Python run.
%      7 3 V layer, and the proposed law of law_proposed (for laws 8, 9 lambda is lambda_0)
%   NOTE: only the adaptive-gain laws (4 and 7 upward) use conditional integration (P.cond_int = 1).
if nargin < 1 || isempty(wins), wins = {'W1','W2'}; end
if nargin < 2 || isempty(lams), lams = [250 100 800]; end
if ischar(wins), wins = {wins}; end
here = fileparts(mfilename('fullpath')); addpath(here);
res = fullfile(here, 'results'); if ~exist(res, 'dir'), mkdir(res); end

%------------------------------------------------------------------ run and compute the metrics
cp = law_proposed(); ca = 7; if cp == 7, ca = 10; end          % ca: fixed-layer variant drawn for comparison
cs = [1:5 ca cp]; nw = numel(wins); nl = numel(lams);
E = cell(nw, nl, 10); t0 = zeros(1, nw); T = [];
fid = fopen(fullfile(res, 'study_controllers.csv'), 'w');
fprintf(fid, ['window,lambda_per_s,controller,ks_V_per_s,cond_int,max_abs_e_V,t_peak_s,rms_e_V,n_outside_layer,' ...
  'n_samples,max_abs_diff_vs_scaled_ADOSMC_V,rms_du_A,run_version,run_date\n']);
for iw = 1:nw
  for il = 1:nl
    Rs = cell(1, 10);
    for c = cs, Rs{c} = run_case(wins{iw}, c, lams(il)); end
    ref = Rs{4}.vdc; t0(iw) = Rs{4}.t0;
    for c = cs
      R = Rs{c}; e = R.vdc - R.P.vref; E{iw,il,c} = e;
      [m, k] = max(abs(e)); d = max(abs(R.vdc - ref)); r = sqrt(mean(e.^2));
      if c <= 2, ks = 'NA'; elseif c == 4 || c >= 7, ks = 'adaptive'; else, ks = sprintf('%g', R.P.ks); end
      if c <= 2, no = 'NA'; else, no = sprintf('%d', R.s.n_outside); end   % PI, DOB-PI have no boundary layer
      fprintf(fid, '%s,%g,%s,%s,%d,%.6f,%.5f,%.6f,%s,%d,%.3e,%.5f,%s,%s\n', wins{iw}, lams(il), ctrl_name(c), ks, ...
        R.P.cond_int, m, R.t0 + (k-1)*R.P.Ts, r, no, numel(e), d, R.s.rms_du_A, R.matlab_version, R.run_date);
      fprintf('%s lam=%3g %-20s max|e| = %8.4f V, rms = %.4f V, outside layer = %5s, difference from the scaled-layer law <= %.2e V, rms du = %.3f A\n', ...
        wins{iw}, lams(il), ctrl_name(c), m, r, no, d, R.s.rms_du_A);
      T = [T; iw, lams(il), c, m, r, R.s.n_outside, d]; %#ok<AGROW>
    end
  end
end
fclose(fid); fprintf('Wrote results/study_controllers.csv\n');

%------------------------------------------------------------------ figure: row = window, column = increasing lambda
% The scaled-layer law is a wide grey band underneath, DOB-PI a thin dashed black line on top, ks = 2600 circles:
% three coinciding curves remain visible.
[ls, order] = sort(lams); Ts = 5e-5; fs = 9; fn = 'Times New Roman';
fig = figure('Units','centimeters', 'Position',[2 2 18 13.5], 'Color','w', 'PaperPositionMode','auto');
W = 0.255*3/nl; H = 0.30*2/nw; h = zeros(1, 10); np = 0;
for iw = 1:nw
  % common time range of the row: covers the |e| peaks of every controller and lambda, plus 0.15 s on both sides
  kp = nan(nl, 10);
  for il = 1:nl, for c = 1:5, [~, kp(il,c)] = max(abs(E{iw,il,c})); end, end
  n = numel(E{iw,1,1}); w = round(0.15/Ts);
  k1 = max(1, min(kp(:)) - w); k2 = min(n, max(kp(:)) + w); k = (k1:k2)'; t = t0(iw) + (k-1)*Ts;
  for ip = 1:nl
    il = order(ip); np = np + 1;
    ax = axes('Position', [0.075 + (ip-1)*(W+0.06), 0.09 + (nw-iw)*(H+0.135), W, H]); hold(ax, 'on');
    km = k(1:round(numel(k)/14):end); y = @(c, q) E{iw,il,c}(q);
    h(4) = plot(ax, t, y(4,k), '-',  'Color',[0.72 0.72 0.72], 'LineWidth',5);
    h(1) = plot(ax, t, y(1,k), '--', 'Color',[0 0.35 0.70],    'LineWidth',1.5);
    h(3) = plot(ax, t, y(3,k), '-.', 'Color',[0.80 0.25 0],    'LineWidth',1.5);
    h(2) = plot(ax, t, y(2,k), '-',  'Color',[0 0 0],          'LineWidth',1);
    h(5) = plot(ax, t0(iw) + (km-1)*Ts, y(5,km), 'o', 'Color',[0 0.45 0.25], 'MarkerSize',5, 'LineWidth',1.2, 'LineStyle','none');
    h(cp) = plot(ax, t, y(cp,k), '-',  'Color',[0.55 0 0.55],    'LineWidth',2);
    grid(ax, 'on'); box(ax, 'on'); xlim(ax, [t(1) t(end)]);
    st = 0.1; if t(end) - t(1) > 0.6, st = 0.4; end
    set(ax, 'XTick', ceil(t(1)/st - 1e-6)*st:st:t(end));
    set(ax, 'FontName',fn, 'FontSize',fs, 'GridColor',[0.6 0.6 0.6], 'GridAlpha',0.3, 'Layer','bottom');
    xlabel(ax, 'Time (s)', 'FontName',fn, 'FontSize',fs);
    if ip == 1, ylabel(ax, 'v_{dc} error (V)', 'FontName',fn, 'FontSize',fs); end
    title(ax, sprintf('(%s) %s, \\lambda = %g s^{-1}', char('a'+np-1), wins{iw}, ls(ip)), ...
      'FontName',fn, 'FontSize',fs-1, 'FontWeight','normal');
  end
end
nm = cell(1, 10); for c = cs, nm{c} = ctrl_name(c); end
lg = legend(h([cp 4 2 5 3 1]), nm([cp 4 2 5 3 1]), 'Orientation','horizontal', 'NumColumns',3);
set(lg, 'FontName',fn, 'FontSize',fs, 'Box','off', 'Units','normalized', 'Position',[0.05 0.915 0.9 0.06]);
f = fullfile(res, 'fig_study_controllers');
exportgraphics(fig, [f '.pdf'], 'ContentType','vector');
exportgraphics(fig, [f '.tif'], 'Resolution',600);
fprintf('Wrote results/fig_study_controllers.pdf and .tif\n');

%------------------------------------------------------------------ figure 2: proposed law against the scaled-layer law and DOB-PI
f2 = figure('Units','centimeters', 'Position',[2 2 18 13.5], 'Color','w', 'PaperPositionMode','auto'); np = 0; q = zeros(1, 4);
for iw = 1:nw
  for ip = 1:nl
    il = order(ip); np = np + 1; [~, kc] = max(abs(E{iw,il,4})); n = numel(E{iw,il,4});
    k = (max(1, kc - round(0.04/Ts)):min(n, kc + round(0.08/Ts)))'; t = 1e3*(k - kc)*Ts;
    ax = axes('Position', [0.075 + (ip-1)*(W+0.06), 0.09 + (nw-iw)*(H+0.135), W, H]); hold(ax, 'on');
    q(1) = plot(ax, t, E{iw,il,4}(k), '-',  'Color',[0.72 0.72 0.72], 'LineWidth',5);
    q(2) = plot(ax, t, E{iw,il,2}(k), '--', 'Color',[0 0 0],          'LineWidth',1.5);
    q(3) = plot(ax, t, E{iw,il,cp}(k), '-',  'Color',[0.55 0 0.55],    'LineWidth',1.5);
    q(4) = plot(ax, t, E{iw,il,ca}(k), ':',  'Color',[0 0.45 0.25],    'LineWidth',1.5);
    grid(ax, 'on'); box(ax, 'on'); xlim(ax, [-40 80]);
    set(ax, 'FontName',fn, 'FontSize',fs, 'GridColor',[0.6 0.6 0.6], 'GridAlpha',0.3, 'Layer','bottom');
    xlabel(ax, sprintf('Time from %.4f s (ms)', t0(iw) + (kc-1)*Ts), 'FontName',fn, 'FontSize',fs);
    if ip == 1, ylabel(ax, 'v_{dc} error (V)', 'FontName',fn, 'FontSize',fs); end
    title(ax, sprintf('(%s) %s, \\lambda = %g s^{-1}', char('a'+np-1), wins{iw}, ls(ip)), 'FontName',fn, 'FontSize',fs-1, 'FontWeight','normal');
  end
end
lg = legend(q([3 4 1 2]), nm([cp ca 4 2]), 'Orientation','horizontal');
set(lg, 'FontName',fn, 'FontSize',fs, 'Box','off', 'Units','normalized', 'Position',[0.05 0.945 0.9 0.04]);
f = fullfile(res, 'fig_proposed_vs_submitted');
exportgraphics(f2, [f '.pdf'], 'ContentType','vector'); exportgraphics(f2, [f '.tif'], 'Resolution',600);
fprintf('Wrote results/fig_proposed_vs_submitted.pdf and .tif\n');
end
