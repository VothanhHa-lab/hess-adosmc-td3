function [mdl, sig] = hess_model(mdl)
% Load the model (default HESS_R1; HESS_R1_T2: tier 2 computed in the model). Rebuilds it when missing or when build_hess_model.m has changed.
here = fileparts(mfilename('fullpath'));
if nargin < 1, mdl = 'HESS_R1'; end
b = double(fileread(fullfile(here, 'build_hess_model.m')));
sig = mod(sum(b(:) .* mod((1:numel(b))', 9973)), 2^40);
f = fullfile(here, [mdl '_sig.mat']); old = -1;
if exist(f, 'file'), q = load(f); old = q.sig; end
if old ~= sig || ~exist(fullfile(here, [mdl '.slx']), 'file')
  build_hess_model(mdl); save(f, 'sig');
end
load_system(fullfile(here, [mdl '.slx']));
end
