function out = hess_sim(mdl, P, IC, LOAD, NOISE, THETA, T_STOP, log_dec, PREVIEW)
% Run the model once with the given set of variables.
in = Simulink.SimulationInput(mdl);
in = setVariable(in, 'P', P);
in = setVariable(in, 'IC', IC);
in = setVariable(in, 'LOAD', LOAD);
in = setVariable(in, 'NOISE', NOISE);
in = setVariable(in, 'THETA', THETA);
in = setVariable(in, 'T_STOP', T_STOP);
if nargin > 8, in = setVariable(in, 'PREVIEW', PREVIEW); end      % HESS_R1_T2 only
in = setBlockParameter(in, [mdl '/Log'], 'Decimation', num2str(log_dec));
out = sim(in);
end
