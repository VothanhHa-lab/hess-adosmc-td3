function P = law_params(P, c)
% LAW_PARAMS  Set the parameters of control law c. Call after hess_params. Proposed law: see law_proposed; nominal lambda: law_nominal.
%   4  law of release V1.0: scaled boundary layer ks/k', constant lambda
%   7  fixed 3 V layer, constant lambda          10 fixed 1.75 V layer, constant lambda (DOB-AG, proposed)
%   8  1.5 V layer, lam_k = min(lambda + 4*max(env(k-1) - 400, 0), 800), P.lam is lambda_0
%   9  as 8, lam_k through a first-order filter P.ltau = 5 ms
P.ctrl_id = min(c, 4); P.phi0 = 0; P.lk = 0; P.ltau = 0; P.cond_int = double(c == 4 || c >= 7);
if c == 5, P.ctrl_id = 3; P.ks = 2600; P.phi = P.ks/240; end
if c == 6, P.ctrl_id = 3; P.ks = 1200; P.phi = P.ks/240; end
if c == 7, P.phi0 = 3; end
if c == 10, P.phi0 = 1.75; end
if c == 8 || c == 9, P.phi0 = 1.5; P.lk = 4; P.leth = 400; P.lmax = 800; end
if c == 9, P.ltau = 0.005; end
P.lam_kf = 1; if P.ltau > 0, P.lam_kf = P.Ts/P.ltau; end
end
