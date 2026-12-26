function T = study_saturation(c)
% STUDY_SATURATION  Saturated scenarios: failure level and mechanism of the DC-bus voltage sag.
%   Runs S1 (US06 x1.1, replay of the tier-2 parameters of TD3 seed 33) and S2 (US06 x1.1, replay of MPC-EMS with load preview),
%   at the nominal lambda of the law (law_nominal). The replayed TD3 schedule comes from the agent of release V1.0.
%   Call: study_saturation (proposed law), study_saturation(4) (scaled-layer law)
%   Output: results/study_saturation_c<c>.csv, study_saturation_S1_c<c>.pdf/.tif, ..._S2_c<c>.pdf/.tif
%   TIME RESOLUTION
%     - v_dc is available at every 50 us sample: min v_dc, time with |e| > 5 V and saturated samples (counter in the model) use 50 us.
%     - Other signals are logged every 0.5 ms: time at each level = (logged samples) x 0.5 ms. Levels 1 and 2 alternate
%       faster than 0.5 ms, so this is a sampled estimate, not an exact duration.
%   LEVEL here is the INSTANTANEOUS value of the signal 'level' (0: |e| <= 5 V and not saturated; 1: |e| > 5 V, sample not saturated;
%   2: saturated sample; 3: |e| > 250 V), unlike the level assigned to a WHOLE RUN in the paper (one saturated sample is level 2).
if nargin < 1, c = law_proposed(); end
lam = law_nominal(c);
here = fileparts(mfilename('fullpath')); addpath(here);
res = fullfile(here, 'results'); if ~exist(res, 'dir'), mkdir(res); end
wins = {'S1','S2'}; V = cell(1,2);
for i = 1:2
  R = run_case(wins{i}, c, lam);
  [q, ev] = metrics(R); V{i} = q;
  draw(R, ev, fullfile(res, sprintf('study_saturation_%s_c%d', wins{i}, c)));
end
T = V{1}; T(:,5) = V{2}(:,4);
fid = fopen(fullfile(res, sprintf('study_saturation_c%d.csv', c)), 'w');
fprintf(fid, 'quantity,unit,time_resolution_ms,S1,S2\n');
for k = 1:size(T,1)
  fprintf(fid, '%s,%s,%s,%.10g,%.10g\n', T{k,1}, T{k,2}, T{k,3}, T{k,4}, T{k,5});
  fprintf('%-46s %-4s S1 = %-12.6g S2 = %.6g\n', T{k,1}, T{k,2}, T{k,4}, T{k,5});
end
fclose(fid); fprintf('Wrote results/study_saturation_c%d.csv and two figures\n', c);
end

function [q, ev] = metrics(R)
P = R.P; L = log_names(); g = @(k) R.log(:, strcmp(L, k));
Ts = P.Ts; dt = R.dt_log; nr = round(dt/Ts); lim = 0.01*P.vref;
% event: |e| > 5 V, intervals less than 50 ms apart are merged (as in Table 9), the deepest event is used
out = find(abs(R.vdc - P.vref) > lim); [vmin, km] = min(R.vdc);
if isempty(out), error('No event with |e| > 5 V'); end
cut = find(diff(out)*Ts >= 0.05);
i0 = out([1; cut+1]); i1 = out([cut; numel(out)]); j = find(i0 <= km & km <= i1, 1);
a = i0(j); b = i1(j);
ka = ceil((a-1)/nr) + 1; kb = floor((b-1)/nr) + 1;       % first and last logged samples of the event
kmin = round((km-1)/nr) + 1;                             % logged sample closest to the minimum of v_dc
ev = struct('t0', (a-1)*Ts, 't1', (b-1)*Ts);
vdc = g('vdc'); vb = g('vb_t'); vC = g('vC'); vt = g('vsc_t'); ib = g('iLb'); isc = g('iLsc'); lv = g('level');
Pa = g('P_avail'); PL = g('P_L'); r = ka:kb;
kc = find(vdc(r) <= vb(r), 1); if isempty(kc), tc = NaN; ec = NaN; else, tc = (kc-1)*dt; ec = vdc(r(kc)); end
Pcont = sustain(P, vb, vC);
E = @(v1, v2) 0.5*P.Cdc*(v1^2 - v2^2);
q = { ...
  'min_vdc','V','0.05', vmin
  'time_of_min_vdc','s','0.05', R.t0 + (km-1)*Ts
  'margin_to_250V_stop','V','0.05', vmin - 0.5*P.vref
  'vb_terminal_near_min_vdc','V','0.5', vb(kmin)
  'ib_near_min_vdc','A','0.5', ib(kmin)
  'vb_minus_rb_ib_near_min_vdc','V','0.5', vb(kmin) - P.rb*ib(kmin)
  'peak_ib_logged','A','0.5', max(ib)
  'peak_ib_over_limit','-','0.5', max(ib)/P.Ibmax
  'peak_isc_logged','A','0.5', max(isc)
  'saturated_samples_in_window','-','0.05', R.s.n_sat
  'total_samples_in_window','-','0.05', R.s.n_samples
  'saturated_fraction_of_window','%','0.05', 100*R.s.n_sat/R.s.n_samples
  'saturated_time_equivalent','s','0.05', R.s.n_sat*Ts
  'time_abs_e_above_5V_in_window','s','0.05', numel(out)*Ts
  'number_of_events_in_window','-','0.05', numel(i0)
  'event_start_time','s','0.05', R.t0 + ev.t0
  'event_duration','s','0.05', (b - a + 1)*Ts
  'level0_time','s','0.5', sum(lv == 0)*dt
  'level1_time','s','0.5', sum(lv == 1)*dt
  'level2_time','s','0.5', sum(lv == 2)*dt
  'level3_time','s','0.5', sum(lv == 3)*dt
  'PL_at_event_start','kW','0.5', PL(ka)/1e3
  'peak_PL_in_event','kW','0.5', max(PL(r))/1e3
  'vC_internal_at_event_start','V','0.5', vC(ka)
  'vsc_terminal_at_event_start','V','0.5', vt(ka)
  'isc_at_event_start','A','0.5', isc(ka)
  'min_vC_internal','V','0.5', min(vC)
  'min_vsc_terminal','V','0.5', min(vt)
  'P_avail_max_in_event','kW','0.5', max(Pa(r))/1e3
  'P_avail_min_in_event','kW','0.5', min(Pa(r))/1e3
  'P_continuous_derived_at_event_start','kW','0.5', Pcont(ka)/1e3
  'time_from_5V_to_vdc_below_vb','ms','0.5', 1e3*tc
  'time_with_vdc_below_vb_in_event','s','0.5', sum(vdc(r) <= vb(r))*dt
  'Cdc_energy_at_vref','J','-', E(P.vref, 0)
  'Cdc_energy_released_start_to_vb','J','0.5', E(R.vdc(a), ec)
  'Cdc_energy_released_start_to_min','J','0.05', E(R.vdc(a), vmin)
  'Cdc_energy_released_vref_to_min','J','0.05', E(P.vref, vmin)
  'max_abs_diff_from_python','V','0.05', R.s.max_abs_diff_V};
end

function Pc = sustain(P, vb, vC)
% Sustainable power (a DERIVED quantity, not a model signal): battery at Ibmax, supercapacitor at the current that brings
% its terminal voltage exactly to vscmin: i = (vC - vscmin)/Resr, at most Iscmax. Losses in r_b, r_sc not subtracted.
i = min(max(vC - P.vscmin, 0)/P.Resr, P.Iscmax);
Pc = vb*P.Ibmax + P.vscmin*i;
end

function draw(R, ev, name)
P = R.P; L = log_names(); g = @(k) R.log(:, strcmp(L, k));
t = R.t0 + (0:size(R.log,1)-1)'*R.dt_log; tv = R.t0 + (0:numel(R.vdc)-1)'*P.Ts;
m = 0.2*(ev.t1 - ev.t0); xl = [max(t(1), R.t0 + ev.t0 - m), min(t(end), R.t0 + ev.t1 + m)];
k = t >= xl(1) & t <= xl(2); kv = tv >= xl(1) & tv <= xl(2); t = t(k); tv = tv(kv);
c = [0 0 0; 0 0.35 0.70; 0.80 0.25 0; 0.62 0.62 0.62]; fs = 9; lw = 1.5; fn = 'Times New Roman';
fig = figure('Units','centimeters','Position',[1 1 18 23],'Color','w','PaperPositionMode','auto');
y0 = [0.81 0.61 0.42 0.23 0.065]; h = [0.17 0.17 0.16 0.16 0.12]; ax = zeros(1,5); lg = cell(1,5);
for i = 1:5
  ax(i) = axes('Parent',fig,'Position',[0.095 y0(i) 0.63 h(i)]); hold(ax(i),'on');
end
Pa = g('P_avail'); Ps = g('P_star'); PL = g('P_L'); vb = g('vb_t'); vC = g('vC'); vt = g('vsc_t');
ib = g('iLb'); isc = g('iLsc'); lv = g('level'); Pc = sustain(P, vb, vC); o = ones(1,2);
% (a) power
p = [plot(ax(1), t, Pa(k)/1e3, '-', 'Color', c(4,:), 'LineWidth', 0.6)
     plot(ax(1), t, Ps(k)/1e3, '-', 'Color', c(3,:), 'LineWidth', 0.8)
     plot(ax(1), t, Pc(k)/1e3, '--', 'Color', c(2,:), 'LineWidth', lw)
     plot(ax(1), t, PL(k)/1e3, '-', 'Color', c(1,:), 'LineWidth', lw)];
lg{1} = legend(ax(1), p, {'P_{avail} (controller limit)','P* (saturated command)','P_{cont} at v_{sc} = v_{sc,min}','P_L (load)'});
ylabel(ax(1), 'Power (kW)'); ylim(ax(1), [0 240]);
% (b) bus voltage
p = [plot(ax(2), tv, R.vdc(kv), '-', 'Color', c(1,:), 'LineWidth', lw)
     plot(ax(2), t, vb(k), '--', 'Color', c(2,:), 'LineWidth', lw)
     plot(ax(2), xl, 1.01*P.vref*o, ':', 'Color', c(3,:), 'LineWidth', 1)
     plot(ax(2), xl, 0.5*P.vref*o, '-.', 'Color', c(3,:), 'LineWidth', lw)];
plot(ax(2), xl, 0.99*P.vref*o, ':', 'Color', c(3,:), 'LineWidth', 1);
lg{2} = legend(ax(2), p, {'v_{dc}','v_b (battery terminal)','\pm1 % band','Stop threshold, 250 V'});
ylabel(ax(2), 'Voltage (V)'); ylim(ax(2), [230 530]);
% (c) supercapacitor
p = [plot(ax(3), t, vt(k), '-', 'Color', c(4,:), 'LineWidth', 0.8)
     plot(ax(3), t, vC(k), '-', 'Color', c(1,:), 'LineWidth', lw)
     plot(ax(3), xl, P.vscmin*o, '--', 'Color', c(3,:), 'LineWidth', lw)];
lg{3} = legend(ax(3), p, {'v_{sc} (terminal)','v_C (internal)','v_{sc,min} = 187.5 V'});
ylabel(ax(3), 'Voltage (V)');
% (d) currents
p = [plot(ax(4), t, isc(k), '-', 'Color', c(4,:), 'LineWidth', 0.8)
     plot(ax(4), t, ib(k), '-', 'Color', c(1,:), 'LineWidth', lw)
     plot(ax(4), xl, P.Ibmax*o, '--', 'Color', c(3,:), 'LineWidth', lw)];
lg{4} = legend(ax(4), p, {'i_{sc}','i_b','i_b limit, 161 A'});
ylabel(ax(4), 'Current (A)');
% (e) instantaneous level: one dot per 0.5 ms log sample
p = plot(ax(5), t, lv(k), '.', 'Color', c(1,:), 'MarkerSize', 5);
lg{5} = legend(ax(5), p, {'Level, one dot per 0.5 ms'});
ylabel(ax(5), 'Level'); ylim(ax(5), [-0.4 3.4]); set(ax(5), 'YTick', 0:3); xlabel(ax(5), 'Cycle time (s)');
for i = 1:5
  set(ax(i), 'FontName', fn, 'FontSize', fs, 'XLim', xl, 'Box', 'on', 'XGrid','on', 'YGrid','on', 'GridAlpha', 0.15);
  set(lg{i}, 'FontName', fn, 'FontSize', fs-1, 'Box', 'off', 'Units','normalized', 'Position', [0.735 y0(i)+0.02 0.255 h(i)-0.04]);
  set(ax(i), 'Position', [0.095 y0(i) 0.63 h(i)]);
  if i < 5, set(ax(i), 'XTickLabel', {}); end
  text(0.012, 0.90, ['(' char(96+i) ')'], 'Parent', ax(i), 'Units','normalized', 'FontName', fn, 'FontSize', fs, 'FontWeight','bold');
end
exportgraphics(fig, [name '.pdf'], 'ContentType','vector');
exportgraphics(fig, [name '.tif'], 'Resolution', 600);
close(fig);
end
