% RUN_ALL  Build the models, run every 3 s study, draw the figures. Whole cycles are separate, see README.md.
%   If interrupted (MATLAB Online limits a session), call run_all again: finished cases are skipped.
%   A study that fails is reported and the next one is run.
cd(fileparts(mfilename('fullpath')));
if ~exist('results', 'dir'), mkdir('results'); end
fprintf('MATLAB %s\n', version);
tasks = {'hess_model;','run_compare','study_controllers','study_reaching','study_saturation;','study_saturation(4);','study_esr','fig_architecture','export_diagram', ...
  'run_cycle_t2(''mpcv'', 1.1, false, ''us06'', 5, 5);'};
failed = {};
for i_task = 1:numel(tasks)
  fprintf('\n=== %s\n', tasks{i_task});
  failed = [failed, run_task(tasks{i_task})]; %#ok<AGROW>
end
if isempty(failed), fprintf('\nFINISHED without errors\n'); else, fprintf('\nERRORS in: %s\n', strjoin(failed, ' | ')); end
