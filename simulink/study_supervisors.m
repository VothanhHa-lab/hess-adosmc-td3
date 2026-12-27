function study_supervisors(sups, scale, c)
% STUDY_SUPERVISORS  Tier 2 computed in Simulink (HESS_R1_T2), whole US06 cycle, no noise, compared with the original Python code.
%   study_supervisors                                 fixed, mpcv, TD3 seeds 11, 22, 33, 110 (seed 110 has the voltage sag), load x1.1, proposed law (law_proposed)
%   study_supervisors({'fixed','td3_33','mpcv'}, 1.1, 4)   scaled-layer law of release V1.0
%   Each case simulates 600 s. If interrupted, repeat the same command; finished segments are kept.
%   Output: results/study_supervisors_x<scale>_c<c>.csv, .pdf, .tif. Other cases: study_supervisors({'rule','mpcp','td3_44','td3_55','td3_66','td3_77','td3_88','td3_99'}).
%   TD3: compare metrics only, not single samples (see run_cycle_t2).
if nargin < 1 || isempty(sups), sups = {'fixed','mpcv','td3_11','td3_22','td3_33','td3_110'}; end
if nargin < 2 || isempty(scale), scale = 1.1; end
if nargin < 3, c = law_proposed(); end
here = fileparts(mfilename('fullpath')); addpath(here); res = fullfile(here, 'results'); if ~exist(res, 'dir'), mkdir(res); end
q = strsplit(strtrim(fileread(fullfile(here, 'data', 'python_tier2_reference.csv'))), {char(13), char(10)});
h = strsplit(q{1}, ','); q = cellfun(@(x) strsplit(x, ','), q(2:end), 'UniformOutput', false);
k = {'max_dev_V','rms_e_V','ib_rms_A','sat_frac','vsc_min_V','vsc_final_V'}; R = cell(1, numel(sups));
md = 'w'; tag = ''; if ~any(strcmp(sups, 'fixed')), tag = ['_' sups{1}]; end      % extra seeds go to a separate file, the main table is not overwritten
fid = fopen(fullfile(res, sprintf('study_supervisors_x%g_c%d%s.csv', scale, c, tag)), md);
fprintf(fid, 'supervisor,quantity,simulink,python,difference,matlab_version\n');
for i = 1:numel(sups)
  r = run_cycle_t2(sups{i}, scale, false, 'us06', 20, [], c); R{i} = r;
  j = find(cellfun(@(x) strcmp(x{3}, sups{i}) && abs(str2double(x{2}) - scale) < 1e-9 && str2double(x{end}) == c, q), 1);
  for m = 1:numel(k)
    p = NaN; if ~isempty(j), p = str2double(q{j}{strcmp(h, k{m})}); end
    fprintf(fid, '%s,%s,%.8g,%.8g,%.3g,%s\n', sups{i}, k{m}, r.(k{m}), p, r.(k{m}) - p, r.matlab_version);
    fprintf('%-8s %-12s Simulink %.6g, Python %.6g\n', sups{i}, k{m}, r.(k{m}), p);
  end
end
fclose(fid);
L = log_names(); v = {'vdc','vC','tau_b','vsc_ref'}; yl = {'v_{dc} (V)','v_C (V)','\tau_b (s)','v_{sc,ref} (V)'};
st = {'-','--','-.',':'}; co = [0 0 0; 0.80 0.25 0; 0 0.35 0.70; 0 0.45 0.25; 0.55 0 0.55; 0.55 0.40 0; 0.45 0.45 0.45];
fig = figure('Units','centimeters','Position',[2 2 18 13],'Color','w','PaperPositionMode','auto'); g = zeros(1, numel(sups));
for a = 1:4
  ax = axes('Position', [0.09 + 0.5*mod(a-1,2), 0.57 - 0.48*floor((a-1)/2), 0.39, 0.30]); hold(ax, 'on');
  for i = 1:numel(sups)
    ic = mod(i-1, 7) + 1; g(i) = plot(ax, R{i}.log(:,1), R{i}.log(:, 1+find(strcmp(L, v{a}))), st{mod(i-1, 4) + 1}, 'Color', co(ic,:), 'LineWidth', 1.5);
  end
  grid(ax,'on'); box(ax,'on'); set(ax, 'FontName','Times New Roman', 'FontSize',9, 'GridAlpha',0.15, 'XLim',[0 600]);
  if a == 3, set(ax, 'YScale','log'); end
  xlabel(ax, 'Time (s)'); ylabel(ax, yl{a}); title(ax, sprintf('(%s)', char(96+a)), 'FontWeight','normal');
end
lg = legend(g, strrep(sups, '_', ' seed '), 'Orientation','horizontal', 'NumColumns',4);
set(lg, 'FontName','Times New Roman', 'FontSize',9, 'Box','off', 'Units','normalized', 'Position',[0.1 0.925 0.8 0.065]);
f = fullfile(res, sprintf('study_supervisors_x%g_c%d%s', scale, c, tag));
exportgraphics(fig, [f '.pdf'], 'ContentType','vector'); exportgraphics(fig, [f '.tif'], 'Resolution',600);
fprintf('Wrote results/study_supervisors_x%g_c%d%s.csv, .pdf, .tif\n', scale, c, tag);
end
