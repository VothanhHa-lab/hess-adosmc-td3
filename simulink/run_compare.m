% RUN_COMPARE  Compare the Simulink voltage with the Python code sample by sample: the 2 worst windows of US06 x 7 controllers x 3 lambda values, plus the proposed law at its nominal lambda.
%   Law 8 (adaptive lambda): while lam_k is changing, the law amplifies rounding errors (Python against Python with a 1e-12 V input
%   difference also separates by up to 0.2 V in single samples). For law 8 compare max|e| and rms, not single samples. The other laws are compared sample by sample.
%   42 to 44 cases of 3 s each. If interrupted, call run_compare again; finished cases are skipped. Cases without a reference file in data/ are skipped, see README.md.
%   Fewer cases: set wins, lams, cs first, e.g.  wins = {'W1'}; lams = 150; cs = 10; run_compare
if ~exist('wins','var'), wins = {'W1','W2'}; end
if ~exist('lams','var'), lams = [250 100 800]; end
cp = law_proposed(); ln = law_nominal(cp);
if ~exist('cs','var'), cs = [cp, 7*ones(1, cp ~= 7), 1:5]; if ~any(lams == ln), lams = [ln lams]; end, end
fid = fopen('results_compare.tmp', 'w');
for iw = 1:numel(wins), for lam = lams, for c = cs
  if ~exist(fullfile(fileparts(which('run_compare')), 'data', sprintf('ref_%s_c%d_lam%d.mat', wins{iw}, c, lam)), 'file'), continue; end
  R = run_case(wins{iw}, c, lam); s = R.s;
  fprintf(fid, '%s,%s,%d,%.8f,%.8f,%.8f,%.8f,%.3e,%g,%g,%s,%s\n', wins{iw}, ctrl_name(c), lam, s.max_dev_V, s.max_dev_python_V, ...
    s.rms_e_V, s.rms_e_python_V, s.max_abs_diff_V, s.n_outside, s.n_outside_python, R.matlab_version, R.run_date);
  fprintf('%s %-20s lam=%3d  max|e| Simulink %.5f V, Python %.5f V, rms %.5f / %.5f V, sample difference %.2e V\n', wins{iw}, ctrl_name(c), lam, ...
    s.max_dev_V, s.max_dev_python_V, s.rms_e_V, s.rms_e_python_V, s.max_abs_diff_V);
end, end, end
fclose(fid); body = fileread('results_compare.tmp'); delete('results_compare.tmp');
fid = fopen(fullfile(fileparts(which('run_compare')), 'results', 'compare_windows.csv'), 'w');
fprintf(fid, 'window,controller,lambda,maxdev_simulink_V,maxdev_python_V,rms_simulink_V,rms_python_V,max_abs_diff_V,n_outside_simulink,n_outside_python,matlab_version,run_date\n%s', body);
fclose(fid); fprintf('Wrote results/compare_windows.csv\n');
