% FIG_ARCHITECTURE  Layered control diagram drawn with MATLAB, exported as vector PDF and 600 dpi TIFF.
%   Each box is one subsystem of HESS_R1.slx; the subsystem name is given in square brackets on its last line.
here = fileparts(which('fig_architecture')); res = fullfile(here, 'results'); if ~exist(res, 'dir'), mkdir(res); end
fig = figure('Units','centimeters','Position',[2 2 18 19],'Color','w','PaperPositionMode','auto');
ax = axes('Position',[0.01 0.01 0.98 0.98]); hold(ax,'on'); axis(ax,[0 180 0 190]); axis(ax,'off');
fn = {'FontName','Times New Roman','FontSize',9,'HorizontalAlignment','center','VerticalAlignment','middle'};
% colour band of each layer: [y bottom, y top], colour, name
B = {150,186,[0.87 0.93 1.00],{'Tier 2','T = 0.1 s'}; 106,146,[0.88 0.96 0.88],{'Tier 1','voltage loop','T_s = 50 {\mu}s'}
     66,102,[1.00 0.96 0.84],{'Tier 1','power','allocation','T_s = 50 {\mu}s'}; 36,62,[0.96 0.90 0.96],{'Current','loops','T_s = 50 {\mu}s'}; 4,32,[0.93 0.93 0.93],{'Plant'}};
for i = 1:5
  patch(ax, [2 178 178 2], [B{i,1} B{i,1} B{i,2} B{i,2}], B{i,3}, 'EdgeColor','none');
  text(ax, 13, (B{i,1}+B{i,2})/2, B{i,4}, fn{:}, 'FontWeight','bold');
end
% box: x, y, width, height, text
Q = hess_params(); Q = law_params(Q, law_proposed()); phitxt = sprintf('\\phi_0 = %g V', Q.phi0);
lamtxt = ['Observer (D_{hat}), gain \lambda;  layer ' phitxt];
if Q.lk > 0, lamtxt = '\lambda_k = min(\lambda + l_\epsilon max(\epsilon - \epsilon_{th}, 0), \lambda_{max})'; end
if Q.ltau > 0, lamtxt = [lamtxt ', filtered']; end
K = {40,154,92,26,{'Supervisor: fixed, SOC rule, TD3 with','safety filter, or MPC-EMS','\theta = (\tau_b, v_{sc,ref}, \lambda)','[Tier2\_Supervisor]'}
     82,111,56,30,{lamtxt,'s = e + c_v\int e dt,  k_s = k_{min} + \beta\epsilon','u = C(-D_{hat} - c_v e - k_s sat(s/\phi_0))','[Tier1\_Voltage\_Controller]'}
     28,111,40,30,{'Current and SC','voltage limits','P_{b,max}, P_{sc,dis}, P_{sc,ch}','[Power\_Limits]'}
     60,71,78,27,{'P* = v_{dc} u,  battery share: low-pass \tau_b','P_{rec} = k_E(E(v_{sc,ref}) - E(v_{sc})), clipped','P_b, P_{sc} clipped, SC shortfall to battery','[Power\_Allocation]'}
     40,40,44,19,{'PI, battery current','[Current\_Loop\_Battery]'}
     94,40,44,19,{'PI, SC current','[Current\_Loop\_SC]'}
     40,8,98,20,{'Battery (R_0), SC (v_{sc} = v_C - R_{esr} i_{sc}), two converters, C_{dc}, load P_L','[HESS\_Plant], [Load\_Power]'}};
for i = 1:size(K,1)
  patch(ax, K{i,1}+[0 K{i,3} K{i,3} 0], K{i,2}+[0 0 K{i,4} K{i,4}], [1 1 1], 'EdgeColor','k', 'LineWidth',1.2);
  text(ax, K{i,1}+K{i,3}/2, K{i,2}+K{i,4}/2, K{i,5}, fn{:}, 'FontSize',8.5);
end
% arrows: polyline [x; y], label, label position, line style
A = {[118 118; 154 141],'\lambda',[121.5 148.2],'-'
     [76 76; 154 98],'\tau_b, v_{sc,ref}',[89 148.2],'-'
     [68 82; 130 130],'u limits',[75 133.5],'-'
     [66 66; 111 98],'P limits',[57.5 104.2],'-'
     [110 110; 111 98],'u',[113.5 104.2],'-'
     [70 70; 71 59],'i_b*',[75 64.2],'-'
     [120 120; 71 59],'i_{sc}*',[126 64.2],'-'
     [62 62; 40 28],'d_b (one-sample delay)',[80 34.2],'-'
     [116 116; 40 28],'d_{sc} (one-sample delay)',[134.5 34.2],'-'
     [138 156 156 138; 18 18 126 126],'',[0 0],'--'
     [156 138; 84 84],'',[0 0],'--'
     [156 138; 50 50],'',[0 0],'--'
     [156 148 148 48 48; 144.5 144.5 144.5 144.5 141],'',[0 0],'--'
     [138 168 168 132; 12 12 167 167],'',[0 0],':'};
A{13,1} = [156 156 48 48; 126 144.5 144.5 141];
for i = 1:size(A,1)
  q = A{i,1}; plot(ax, q(1,:), q(2,:), 'k', 'LineStyle',A{i,4}, 'LineWidth',1.5);
  d = q(:,end) - q(:,end-1); d = d/norm(d); n = [-d(2); d(1)]; p = q(:,end);
  patch(ax, [p(1), p(1)-3*d(1)+1.1*n(1), p(1)-3*d(1)-1.1*n(1)], [p(2), p(2)-3*d(2)+1.1*n(2), p(2)-3*d(2)-1.1*n(2)], 'k', 'EdgeColor','k');
  if ~isempty(A{i,2}), text(ax, A{i,3}(1), A{i,3}(2), A{i,2}, fn{:}); end
end
text(ax, 160, 73, 'measured v_{dc}, i_b, i_{sc}, v_b, v_{sc}', fn{:}, 'Rotation',90, 'FontSize',8.5);
text(ax, 171.5, 95, 'v_C, i_b, SOC and Tier 1 statistics', fn{:}, 'Rotation',90, 'FontSize',8.5);
exportgraphics(fig, fullfile(res, 'fig_architecture.pdf'), 'ContentType','vector');
exportgraphics(fig, fullfile(res, 'fig_architecture.tif'), 'Resolution',600);
fprintf('Wrote results/fig_architecture.pdf and .tif\n');
