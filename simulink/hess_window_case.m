function [P, IC, LOAD, NOISE, THETA, T_STOP, REF] = hess_window_case(win, c, lam)
% Inputs of one 3 s window: initial state, load, noise and tier-2 parameters taken from the original Python run.
%   win: 'W1','W2' (US06, with noise), 'N1' (as W1, no noise), 'S1','S2' (US06 x1.1, saturated)
%   c  : 1 PI, 2 DOB-PI, 3 DO-SMC ks=120, 4 scaled layer, 5 DO-SMC ks=2600 (sized over the whole lambda range)
%        7, 8, 9, 10 fixed-layer variants, see law_params. lam is lambda (lambda_0 for 8, 9)
here = fileparts(mfilename('fullpath'));
W = load(fullfile(here, 'data', ['window_' win '.mat']));
REF = load(fullfile(here, 'data', sprintf('ref_%s_c%d_lam%d.mat', win, c, lam)));
P = hess_params();
f = fieldnames(REF.Pset);
for i = 1:numel(f), P.(f{i}) = REF.Pset.(f{i}); end
P = law_params(P, c);                         % same parameters as the Python code (REF.Pset)
IC = REF.IC; IC.sum_Ps = 0;
LOAD = [W.t_load(:), W.P_load(:)];
T_STOP = W.T;
n = size(W.noise, 1);
NOISE = [noise_time(n, P.Ts), W.noise];
THETA = REF.theta;
THETA(2:end,1) = THETA(2:end,1) - P.Ts/2;     % pick the right value at the 0.1 s update instants
THETA(end+1,:) = [T_STOP + 1, THETA(end,2:end)];
end
