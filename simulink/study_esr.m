% STUDY_ESR  Internal voltage v_C and terminal voltage v_sc = v_C - R_esr*i_sc of the supercapacitor in Eqs. (7), (17), (18).
%   Runs W1, W2, S1, S2 (proposed law, nominal lambda) with run_case, then post-processes the true (noise-free) signals, 0.5 ms log.
%   results/study_esr.csv         difference in each case and analytical bound at |i_sc| = 800 A
%   results/study_esr_cutoff.csv  discharge cut-off of 187.5 V (on the measured terminal voltage) expressed as v_C for a given current
%   results/study_esr.pdf, .tif   figure for W1, S1, S2
%   Convention: i_sc > 0 is discharge. Energy error = (E(v_sc) - E(v_C))/E(v_C), E(v) = 0.5*Csc*v^2.
%   P_rec is recomputed here on the same trajectory. This is not a closed-loop run with P_rec based on v_C.
%   A peak between two log samples (0.5 ms) can be slightly larger than the tabulated value.
here = fileparts(which('study_esr')); addpath(here);
res = fullfile(here, 'results'); if ~exist(res, 'dir'), mkdir(res); end
wins = {'W1','W2','S1','S2'}; L = log_names(); D = cell(1, 4);
P = hess_params(); E = @(v) 0.5*P.Csc*v.^2;
prec = @(vref, v) min(max(P.kE*(E(vref) - E(v)), -P.Prec_max), P.Prec_max);

hdr = ['case,max_abs_isc_A,max_abs_dv_V,max_abs_dE_pct,rms_dE_pct,max_abs_dE_kJ,max_abs_dPrec_W,mean_abs_dPrec_W,mean_dPrec_W,' ...
  'max_abs_Prec_terminal_W,rms_dPrec_over_rms_Prec_internal_pct,mean_abs_dPrec_over_mean_abs_Psc_pct,ib_ref_at_limit_pct,cutoff_pct,n_cutoff_entries_min,' ...
  'vC_first_cutoff_V,vsc_t_min_V,vC_min_V,E_above_floor_first_cutoff_kJ,Rloss_over_Eterm_discharge_pct'];
fid = fopen(fullfile(res, 'study_esr.csv'), 'w'); fprintf(fid, '%s\n', hdr);
for k = 1:4
  R = run_case(wins{k}, law_proposed(), law_nominal(law_proposed())); g = @(nm) R.log(:, strcmp(L, nm));
  d = struct(); d.t = R.t0 + (0:size(R.log,1)-1)'*R.dt_log;
  d.vC = g('vC'); d.vt = g('vsc_t'); d.i = g('iLsc'); d.vref = g('vsc_ref');
  d.dE = 100*(E(d.vt) - E(d.vC))./E(d.vC);
  d.Pt = prec(d.vref, d.vt); d.Pc = prec(d.vref, d.vC); d.dP = d.Pt - d.Pc;
  % P_avail (from measured values) loses the term v_sc*800 A when discharge is cut off
  d.cut = g('P_avail') < P.Ibmax*g('vb_t') + 0.5*P.vscmin*P.Iscmax;
  j = find(d.cut, 1); vc1 = NaN; e1 = NaN;
  if ~isempty(j), vc1 = d.vC(j); e1 = (E(vc1) - E(P.vscmin))/1e3; end
  q = d.i > 0; loss = 100*sum(P.Resr*d.i(q).^2)/sum(d.vt(q).*d.i(q));
  row = [max(abs(d.i)), max(abs(d.vC - d.vt)), max(abs(d.dE)), sqrt(mean(d.dE.^2)), max(abs(E(d.vt) - E(d.vC)))/1e3, ...
    max(abs(d.dP)), mean(abs(d.dP)), mean(d.dP), max(abs(d.Pt)), 100*sqrt(mean(d.dP.^2)/mean(d.Pc.^2)), 100*mean(abs(d.dP))/mean(abs(d.vt.*d.i)), ...
    100*mean(abs(g('iLb_ref')) >= P.Ibmax*(1 - 1e-9)), 100*mean(d.cut), sum(diff([0; d.cut]) == 1), vc1, min(d.vt), min(d.vC), e1, loss];
  fprintf(fid, '%s%s\n', wins{k}, sprintf(',%.6g', row));
  fprintf('%s: |i|max %.1f A, |vC-vsc|max %.2f V, energy error max %.2f %% (RMS %.2f %%), dP_rec max %.0f W, mean %.0f W, discharge cut-off in %.2f %% of samples (at least %d times)\n', ...
    wins{k}, row(1), row(2), row(3), row(4), row(6), row(7), row(13), row(14));
  if ~isempty(j), fprintf('    first cut-off: v_C = %.2f V, %.1f kJ left above 187.5 V\n', vc1, e1); end
  D{k} = d;
end

%---------- Analytical bound: |i_sc| = 800 A, v_C in [187.5, 375] V, every v_ref in the box [250, 362.5] V
%  *_all: whole v_C range. *_allowed: only points where the terminal voltage has not reached the discharge (charge) cut-off.
vC = (P.vscmin:0.1:P.vscmax)'; vref = 250:0.5:362.5; dv = P.Resr*P.Iscmax;
nm = {'bound_discharge_all','bound_discharge_allowed','bound_charge_all','bound_charge_allowed'};
for k = 1:4
  sg = 1 - 2*(k > 2); vt = vC - sg*dv; ok = true(size(vC));
  if k == 2, ok = vt > P.vscmin; elseif k == 4, ok = vt < P.vscmax; end
  a = vC(ok); b = vt(ok);
  dPm = abs(prec(repmat(vref, numel(b), 1), repmat(b, 1, numel(vref))) - prec(repmat(vref, numel(a), 1), repmat(a, 1, numel(vref))));
  row = NaN(1, 19); row([1 2 3 5 6]) = [P.Iscmax, dv, max(abs(100*(E(b) - E(a))./E(a))), max(abs(E(b) - E(a)))/1e3, max(dPm(:))];
  row([16 17]) = [min(b), min(a)];
  fprintf(fid, '%s%s\n', nm{k}, sprintf(',%.6g', row));
  fprintf('%s: v_C %.1f..%.1f V, energy error max %.1f %%, %.0f kJ, dP_rec max %.0f W\n', nm{k}, min(a), max(a), row(3), row(5), row(6));
end
fclose(fid);

%---------- Discharge cut-off expressed as v_C; largest discharge power at a given v_C without touching the cut-off
fid = fopen(fullfile(res, 'study_esr_cutoff.csv'), 'w');
fprintf(fid, 'isc_A,esr_drop_V,vC_at_cutoff_V,Psc_terminal_at_cutoff_kW,E_unused_kJ,E_unused_pct_of_vscmin_to_vscref,E_unused_pct_of_vscmin_to_vscmax\n');
for i = [100 200 400 600 800]
  v = P.vscmin + P.Resr*i; un = E(v) - E(P.vscmin);
  fprintf(fid, '%g,%.4g,%.5g,%.5g,%.5g,%.4g,%.4g\n', i, P.Resr*i, v, P.vscmin*i/1e3, un/1e3, ...
    100*un/(E(P.vsc_ref) - E(P.vscmin)), 100*un/(E(P.vscmax) - E(P.vscmin)));
end
fclose(fid);

%---------- Figure
fnt = {'FontName','Times New Roman','FontSize',9}; cr = [0.80 0.25 0.05]; cb = [0 0.27 0.55];
fig = figure('Color','w','Units','centimeters','Position',[2 2 18 17]);
sel = [1 3 4]; ttl = {'W1: US06','S1: US06 \times 1.1, TD3','S2: US06 \times 1.1, MPC-EMS'};
yl = {'Voltage (V)','i_{sc} (A)','Energy error (%)','P_{rec} (kW)'};
for c = 1:3
  d = D{sel(c)};
  for r = 1:4
    ax = axes('Units','normalized','Position',[0.075+(c-1)*0.32, 0.785-(r-1)*0.235, 0.255, 0.165]); hold(ax, 'on');
    if r == 1
      h1 = plot(ax, d.t, d.vt, '-', 'Color', cr, 'LineWidth', 1.5);
      h2 = plot(ax, d.t, d.vC, '--', 'Color', cb, 'LineWidth', 1.5);
      if c > 1
        plot(ax, d.t([1 end]), P.vscmin*[1 1], 'k:', 'LineWidth', 1.5);
        text(ax, d.t(1)+2.95, P.vscmin, 'v_{sc,min}', fnt{:}, 'FontSize', 8, 'HorizontalAlignment','right', 'VerticalAlignment','top');
      end
      title(ax, ttl{c}, fnt{:}, 'FontWeight','normal');
      y = [d.vt; d.vC]; ylim(ax, [min(y), max(y)] + (max(y) - min(y))*[-0.1 0.6]);   % leave room for the legend
      legend(ax, [h2 h1], {'v_C','v_{sc}'}, 'Location','north', 'Orientation','horizontal', fnt{:}, 'FontSize', 8);
    elseif r == 2
      plot(ax, d.t, d.i, 'k-', 'LineWidth', 1.5);
    elseif r == 3
      plot(ax, d.t, d.dE, 'k-', 'LineWidth', 1.5);
    else
      h1 = plot(ax, d.t, d.Pt/1e3, '-', 'Color', cr, 'LineWidth', 1.5);
      h2 = plot(ax, d.t, d.Pc/1e3, '--', 'Color', cb, 'LineWidth', 1.5);
      y = [d.Pt; d.Pc]/1e3; ylim(ax, [min(y), max(y)] + (max(y) - min(y))*[-0.1 0.6]);
      legend(ax, [h2 h1], {'from v_C','from v_{sc}'}, 'Location','north', 'Orientation','horizontal', fnt{:}, 'FontSize', 8);
      xlabel(ax, 'Time (s)', fnt{:});
    end
    if c == 1, ylabel(ax, yl{r}, fnt{:}); end
    set(ax, fnt{:}, 'Box','on', 'XGrid','on', 'YGrid','on', 'GridColor',[0.6 0.6 0.6], 'GridAlpha',0.3, 'XLim', [d.t(1) d.t(1)+3]);
    text(ax, 0.02, 1.09, sprintf('(%c)', 'a' + (r-1)*3 + c - 1), 'Units','normalized', fnt{:});
  end
end
exportgraphics(fig, fullfile(res, 'study_esr.pdf'), 'ContentType','vector');
exportgraphics(fig, fullfile(res, 'study_esr.tif'), 'Resolution', 600);
fprintf('Wrote results/study_esr.csv, study_esr_cutoff.csv, study_esr.pdf, study_esr.tif\n');
