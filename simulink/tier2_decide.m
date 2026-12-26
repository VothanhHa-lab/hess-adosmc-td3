function y = tier2_decide(u)
% TIER2_DECIDE  One tier-2 decision (every 0.1 s), called by the Interpreted MATLAB Function block of HESS_R1_T2.
%   u = [kind; agent; sum_e2; n_sat; sum_Ps; z; lam_prev; e_prev; Pbf; env; vC; iLb; soc; state(57); preview(20)]
%   y = [tau_b; vsc_ref; lambda; state_next(57)]
%   kind : 1 fixed, 2 SOC rule, 3 TD3 (trained actor network), 4 MPC-EMS with held load, 5 MPC-EMS with load preview
%   agent: 1-9 old networks, trained with the law of release V1.0: 1-3 filter v2 (seeds 11/22/33), 4-6 no filter, 7-9 filter v1.
%          10-25 networks retrained with the final law: 10-19 filter v2 (seeds 11..110), 20-22 no filter, 23-25 filter v1
%   state: [previous theta(3); number of Dhat samples (-1 = just started); Dhat(50); accumulated sums at the last call(3)]
%   Rewritten from src/hess/env.py, supervisors.py, td3.py. The networks are not retrained.
persistent C
if isempty(C)
  q = load(fullfile(fileparts(mfilename('fullpath')), 'data', 'tier2.mat')); C = q.C;
end
u = u(:); kind = u(1); st = u(14:70); PV = u(71:90);
th = st(1:3); nh = st(4); H = st(5:54); cum = u(3:5);
D = u(6) + u(7)*u(8);                                  % Dhat = z + lam_k*e (value of the previous step)
vC = u(11); iLb = u(12); vb = C.ocv_nom + C.ocv_slope*(u(13) - C.soc_ref) - C.R0b*iLb;
if nh < 0                                              % first decision: no statistics yet
  dc = zeros(3,1); h = D; nh = 0;
else
  dc = (cum - st(55:57)) / 2000;
  if nh < 50, nh = nh + 1; H(nh) = D; else, H = [H(2:50); D]; end
  h = H(1:nh);
end
switch kind
  case 1
    new = [C.theta0(1); C.theta0(2); th(3)];           % lambda keeps its initial value (P.lam)
  case 2
    soc = (vC - C.vscmin)/(C.vscmax - C.vscmin); w = clip((soc - 0.2)/0.6, 0, 1);
    new = [C.rule_tau(1) + w*(C.rule_tau(2) - C.rule_tau(1)); C.theta0(2); th(3)];
  case 3
    lt = log(C.tau_range);
    o = [sqrt(dc(1))/2; D/C.d_norm; mean(h(max(1,end-9):end))/C.d_norm; mean(h)/C.d_norm; ...
         2*(vC - C.vscmin)/(C.vscmax - C.vscmin) - 1; iLb/C.Ibmax; ...
         2*(log(th(1)) - lt(1))/(lt(2) - lt(1)) - 1; 2*(th(2) - C.vsc_range(1))/diff(C.vsc_range) - 1; ...
         2*(th(3) - C.lam_range(1))/diff(C.lam_range) - 1; dc(2); u(10)/5000];
    o = clip(o, -5, 5); A = C.agent{u(2)};
    x = max(A.W1'*o + A.b1(:), 0); x = max(A.W2'*x + A.b2(:), 0); a = tanh(A.W3'*x + A.b3(:));
    ver = [2 2 2 0 0 0 1 1 1, 2*ones(1,10), 0 0 0 1 1 1]; ver = ver(u(2));
    if ver == 0, tr = C.u_tau_range; vr = C.u_vsc_range; lr = C.u_lam_range;
    else, tr = C.tau_range; vr = C.vsc_range; lr = C.lam_range; end
    lt = log(tr);
    new = [exp(lt(1) + 0.5*(a(1)+1)*(lt(2)-lt(1))); vr(1) + 0.5*(a(2)+1)*(vr(2)-vr(1)); lr(1) + 0.5*(a(3)+1)*(lr(2)-lr(1))];
    if ver > 0, new = safety_filter(C, th, new, vb, ver); end
  otherwise
    if kind == 5, PL = PV; elseif dc(3) ~= 0, PL = dc(3)*ones(20,1); else, PL = u(9)*ones(20,1); end
    g = linspace(-1, 1, 5); c = zeros(3, 25); k = 0;
    for i = 1:5
      for j = 1:5                                      % 25 candidates, held over the 2 s horizon
        k = k + 1; c(:,k) = safety_filter(C, th, [th(1)*exp(g(i)*C.rate_log_tau); th(2) + g(j)*C.rate_vsc; th(3)], vb, 2);
      end
    end
    J = ems_cost(C, c(1,:), c(2,:), u(9), vC, vb, PL); [~, k] = min(J); cb = c(:,k);
    new = safety_filter(C, th, cb, vb, 2);
end
y = [new(:); new(:); nh; H; cum];
end

function th = safety_filter(C, prev, th, vb, ver)
% Safety filter: rate limits, parameter box, energy and power reserve of the supercapacitor
lt = clip(log(th(1)), log(prev(1)) - C.rate_log_tau, log(prev(1)) + C.rate_log_tau); th(1) = exp(lt);
th(2) = clip(th(2), prev(2) - C.rate_vsc, prev(2) + C.rate_vsc);
th(3) = clip(th(3), prev(3) - C.rate_lam, prev(3) + C.rate_lam);
Pb = vb*C.Ibmax;
v_lo = sqrt(C.vscmin^2 + 2*C.reserve_s*max(C.P_trac_max - Pb, 0)/C.Csc);
v_hi = sqrt(max(C.vscmax^2 - 2*C.reserve_s*max(C.P_regen_max - Pb, 0)/C.Csc, 0));
if ver >= 2
  v_lo = max(v_lo, sqrt((max(C.P_trac_max - Pb, 0)/C.Iscmax)^2 + 2*C.E_res/C.Csc));
end
th(2) = clip(th(2), max(v_lo, C.vsc_range(1)), min(v_hi, C.vsc_range(2)));
th(1) = clip(th(1), C.tau_range(1), C.tau_range(2)); th(3) = clip(th(3), C.lam_range(1), C.lam_range(2));
end

function J = ems_cost(C, tau, vref, Pbf, v, vb, PL)
% MPC-EMS cost on the energy model, same as MPCEMSSupervisor._cost
a = 1 - exp(-0.1./tau); Pm = vb*C.Ibmax; J = zeros(size(tau)); ibp = J;      % tau, vref: vectors of the candidates
for k = 1:numel(PL)
  Pbf = Pbf + a.*(PL(k) - Pbf);
  Prec = clip(C.kE*0.5*C.Csc*(vref.^2 - v.^2), -C.Prec_max, C.Prec_max);
  Pb1 = clip(Pbf + Prec, -Pm, Pm);
  Psc = clip(PL(k) - Pb1, -(v < C.vscmax).*v*C.Iscmax, (v > C.vscmin).*v*C.Iscmax);
  Pb = clip(PL(k) - Psc, -Pm, Pm); def = abs(PL(k) - Pb - Psc);
  v = sqrt(max(v.^2 - 2*Psc*0.1/C.Csc, 1)); ib = Pb/vb;
  J = J + C.w_rms*(ib/C.Ibmax).^2;
  if k > 1, J = J + C.w_slew*((ib - ibp)/0.1/C.slew_ref).^2; end
  J = J + C.w_sat*min(def/C.deficit_ref, 1) + C.w_soc*(max(C.pen_lo - v, 0)/C.pen_lo_s).^2 + C.w_soc*(max(v - C.pen_hi, 0)/C.pen_hi_s).^2;
  ibp = ib;
end
J = J/numel(PL);
end

function y = clip(x, lo, hi)
y = min(max(x, lo), hi);
end
