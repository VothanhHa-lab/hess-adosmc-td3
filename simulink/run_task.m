function failed = run_task(cmd)
% Run one command in its own workspace. Returns {} on success and {cmd} on error.
failed = {};
try
  eval(cmd);
catch err
  failed = {cmd}; fprintf('ERROR: %s\n', err.message);
  for k = 1:numel(err.stack), fprintf('  %s, line %d\n', err.stack(k).name, err.stack(k).line); end
end
end
