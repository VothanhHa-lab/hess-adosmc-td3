% EXPORT_DIAGRAM  Print the actual Simulink block diagrams (top level and each subsystem) to vector PDF in results/diagrams/.
%   Needs MATLAB with a display (MATLAB Online works). The wire routing is decided by Simulink.
here = fileparts(which('export_diagram')); out = fullfile(here, 'results', 'diagrams'); if ~exist(out, 'dir'), mkdir(out); end
mdl = hess_model('HESS_R1'); open_system(mdl);
s = [{mdl}; find_system(mdl, 'SearchDepth', 1, 'BlockType', 'SubSystem')];
for i = 1:numel(s)
  f = strrep(s{i}, '/', '_'); open_system(s{i});
  set_param(s{i}, 'PaperPositionMode', 'auto', 'PaperOrientation', 'landscape');
  print(['-s' s{i}], '-dpdf', fullfile(out, [f '.pdf']));
  fprintf('Printed %s.pdf\n', f);
end
