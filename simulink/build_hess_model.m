function build_hess_model(mdl)
% BUILD_HESS_MODEL  Build the Simulink model HESS_R1.slx (tier 1 and plant) or HESS_R1_T2.slx (with the supervisor).
%   Basic Simulink blocks only. No Simscape, MATLAB Function block or MEX is needed.
%   Equations follow src/hess/kernel_sup.py (functions deriv_t and ctrl_step2).
%   ctrl_id: 1 = PI, 2 = DOB-PI, 3 = DO-SMC (fixed gain), 4 = adaptive-gain law (A-DO-SMC / DOB-AG)
%   Parameters of each law (layer P.phi0, observer adaptation P.lk, filter P.ltau) are set in law_params.m
%   Structure:
%     Diagnostics         true and estimated observer error, reaching ratio ks/|D~|, boundary layer
%     P.ctrl_id, P.ks, P.phi select the controller
%     Diagnostics/level   0 normal, 1 deviation > 1 %, 2 saturated, 3 outside [0.5, 1.5] v_ref
%     Each control layer is a subsystem of its own
%     Power_Allocation    includes the recovery power P_rec
%     Both the internal voltage vC and the terminal voltage vsc_t of the supercapacitor are logged
if nargin < 1, mdl = 'HESS_R1'; end
if bdIsLoaded(mdl), close_system(mdl, 0); end
new_system(mdl);
Ts = 'P.Ts'; Ts2 = 'P.Ts*2000';                      % 50 us and 0.1 s
t2 = strcmp(mdl, 'HESS_R1_T2');                      % true: TD3, MPC-EMS and SOC rule are COMPUTED inside the model

%---------------------------------------------------------------- Load
sub(mdl, 'Load_Power', {}, {'P_L','kL'}, {
  'FromWorkspace','P_table',{},{'VariableName','LOAD','SampleTime','0','Interpolate','on','OutputAfterFinalValue','Holding final value'}
  'Gain','kL',{'P_table'},{'Gain','P.load_scale'}});

%------------------------------------------------- Plant (continuous, averaged)
sub(mdl, 'HESS_Plant', {'d_b','d_sc','P_L'}, ...
  {'vdc','Int_vdc'; 'iLb','Int_iLb'; 'iLsc','Int_iLsc'; 'vb_t','Sum_vb'; 'vsc_t','Sum_vsc'; 'vC','Int_vC'; 'soc','Int_soc'; 'dvdc','inv_Cdc'}, {
  'Constant','One',{},{'Value','1'}
  'Sum','Off_b',{'One','d_b'},{'Inputs','+-'}
  'Sum','Off_sc',{'One','d_sc'},{'Inputs','+-'}
  'Product','iinj_b',{'Off_b','Int_iLb'},{'Inputs','**'}
  'Product','iinj_sc',{'Off_sc','Int_iLsc'},{'Inputs','**'}
  'Product','i_load',{'P_L','Int_vdc'},{'Inputs','*/'}
  'Sum','Sum_dc',{'iinj_b','iinj_sc','i_load'},{'Inputs','++-'}
  'Gain','inv_Cdc',{'Sum_dc'},{'Gain','1/P.Cdc'}
  'Integrator','Int_vdc',{'inv_Cdc'},{'InitialCondition','IC.vdc'}
  'Constant','OCV0',{},{'Value','P.ocv_nom - P.ocv_slope*P.soc_ref'}
  'Gain','OCV_slope',{'Int_soc'},{'Gain','P.ocv_slope'}
  'Gain','R0b',{'Int_iLb'},{'Gain','P.R0b'}
  'Sum','Sum_vb',{'OCV0','OCV_slope','R0b'},{'Inputs','++-'}
  'Gain','rb',{'Int_iLb'},{'Gain','P.rb'}
  'Product','vsw_b',{'Off_b','Int_vdc'},{'Inputs','**'}
  'Sum','Sum_Lb',{'Sum_vb','rb','vsw_b'},{'Inputs','+--'}
  'Gain','inv_Lb',{'Sum_Lb'},{'Gain','1/P.Lb'}
  'Integrator','Int_iLb',{'inv_Lb'},{'InitialCondition','IC.iLb'}
  'Gain','Resr',{'Int_iLsc'},{'Gain','P.Resr'}
  'Sum','Sum_vsc',{'Int_vC','Resr'},{'Inputs','+-'}
  'Gain','rsc',{'Int_iLsc'},{'Gain','P.rsc'}
  'Product','vsw_sc',{'Off_sc','Int_vdc'},{'Inputs','**'}
  'Sum','Sum_Lsc',{'Sum_vsc','rsc','vsw_sc'},{'Inputs','+--'}
  'Gain','inv_Lsc',{'Sum_Lsc'},{'Gain','1/P.Lsc'}
  'Integrator','Int_iLsc',{'inv_Lsc'},{'InitialCondition','IC.iLsc'}
  'Gain','inv_Csc',{'Int_iLsc'},{'Gain','-1/P.Csc'}
  'Integrator','Int_vC',{'inv_Csc'},{'InitialCondition','IC.vC'}
  'Gain','inv_Qb',{'Int_iLb'},{'Gain','-P.eta_b/(3600*P.Qb)'}
  'Integrator','Int_soc',{'inv_Qb'},{'InitialCondition','IC.soc'}});

%---------------------------------------------------- Measurement: sampling Ts + noise
sub(mdl, 'Measurement', {'vdc','iLb','iLsc','vb_t','vsc_t'}, ...
  {'vdc_m','S1';'iLb_m','S2';'iLsc_m','S3';'vb_m','S4';'vsc_m','S5'}, {
  'FromWorkspace','Noise',{},{'VariableName','NOISE','SampleTime',Ts,'Interpolate','off','OutputAfterFinalValue','Holding final value'}
  'Demux','NoiseSplit',{'Noise'},{'Outputs','5'}
  'ZeroOrderHold','Z1',{'vdc'},{'SampleTime',Ts}
  'ZeroOrderHold','Z2',{'iLb'},{'SampleTime',Ts}
  'ZeroOrderHold','Z3',{'iLsc'},{'SampleTime',Ts}
  'ZeroOrderHold','Z4',{'vb_t'},{'SampleTime',Ts}
  'ZeroOrderHold','Z5',{'vsc_t'},{'SampleTime',Ts}
  'Gain','N1',{'NoiseSplit/1'},{'Gain','P.sig_v'}
  'Gain','N2',{'NoiseSplit/2'},{'Gain','P.sig_i'}
  'Gain','N3',{'NoiseSplit/3'},{'Gain','P.sig_i'}
  'Gain','N4',{'NoiseSplit/4'},{'Gain','P.sig_v'}
  'Gain','N5',{'NoiseSplit/5'},{'Gain','P.sig_v'}
  'Sum','S1',{'Z1','N1'},{'Inputs','++'}
  'Sum','S2',{'Z2','N2'},{'Inputs','++'}
  'Sum','S3',{'Z3','N3'},{'Inputs','++'}
  'Sum','S4',{'Z4','N4'},{'Inputs','++'}
  'Sum','S5',{'Z5','N5'},{'Inputs','++'}});

%---- Tier 2: supervisor. THETA = [t, tau_b, vsc_ref, lambda], updated every 0.1 s.
%      Fixed parameters -> constant THETA. TD3, MPC-EMS -> REPLAY of the trajectory recorded in Python, not recomputed here.
if ~t2
sub(mdl, 'Tier2_Supervisor', {}, {'tau_b','Theta_split/1';'vsc_ref','Theta_split/2';'lambda','Theta_split/3'}, {
  'FromWorkspace','Theta',{},{'VariableName','THETA','SampleTime',Ts,'Interpolate','off','OutputAfterFinalValue','Holding final value'}
  'Demux','Theta_split',{'Theta'},{'Outputs','3'}});
else
% u(90) -> tier2_decide -> y(60) = [tau_b; vsc_ref; lambda; next state(57)]. Only this model calls a MATLAB function.
sub(mdl, 'Tier2_Supervisor', {'sum_e2','n_sat','sum_Ps','z','lam_prev','e_prev','Pbf','env','vC','iLb','soc'}, ...
  {'tau_b','Theta_split/1';'vsc_ref','Theta_split/2';'lambda','Theta_split/3';'state','State'}, {
  'Constant','Kind',{},{'Value','P.t2_kind'}
  'Constant','Agent',{},{'Value','P.t2_agent'}
  'FromWorkspace','Preview',{},{'VariableName','PREVIEW','SampleTime',Ts2,'Interpolate','off','OutputAfterFinalValue','Holding final value'}
  'Mux','InMux',{'Kind','Agent','sum_e2','n_sat','sum_Ps','z','lam_prev','e_prev','Pbf','env','vC','iLb','soc','State','Preview'},{'Inputs','15'}
  'ZeroOrderHold','Sample',{'InMux'},{'SampleTime',Ts2}
  'simulink/User-Defined Functions/Interpreted MATLAB Function','Decide',{'Sample'},{'MATLABFcn','tier2_decide','OutputDimensions','60','Output1D','on'}
  'Demux','Theta_split',{'Decide'},{'Outputs','[1 1 1 57]'}
  'UnitDelay','State',{'Theta_split/4'},{'InitialCondition','IC.t2','SampleTime',Ts2}});
end

%------------------------------------- Power limits from the battery and supercapacitor currents
sub(mdl, 'Power_Limits', {'vdc_m','vb_m','vsc_m'}, ...
  {'Pb_max','Pb_max_';'Psc_dis','Psc_dis_';'Psc_ch','Psc_ch_';'u_max','umax';'u_min','umin';'P_avail','Pmax'}, {
  'Constant','Iscmax',{},{'Value','P.Iscmax'}
  'Constant','Zero',{},{'Value','0'}
  'Constant','Vscmin',{},{'Value','P.vscmin'}
  'Constant','Vscmax',{},{'Value','P.vscmax'}
  'RelationalOperator','can_dis',{'vsc_m','Vscmin'},{'Operator','>'}
  'RelationalOperator','can_ch',{'vsc_m','Vscmax'},{'Operator','<'}
  'Switch','Idis',{'Iscmax','can_dis','Zero'},{'Criteria','u2 ~= 0'}
  'Switch','Ich',{'Iscmax','can_ch','Zero'},{'Criteria','u2 ~= 0'}
  'Gain','Pb_max_',{'vb_m'},{'Gain','P.Ibmax'}
  'Product','Psc_dis_',{'vsc_m','Idis'},{'Inputs','**'}
  'Product','Psc_ch_',{'vsc_m','Ich'},{'Inputs','**'}
  'Sum','Pmax',{'Pb_max_','Psc_dis_'},{'Inputs','++'}
  'Sum','Pmin',{'Pb_max_','Psc_ch_'},{'Inputs','--'}
  'Product','umax',{'Pmax','vdc_m'},{'Inputs','*/'}
  'Product','umin',{'Pmin','vdc_m'},{'Inputs','*/'}});

%------------------------- Tier 1: DC-bus voltage loop (disturbance observer + control law)
sub(mdl, 'Tier1_Voltage_Controller', {'vdc_m','lambda','u_max','u_min'}, ...
  {'u','u_sat';'u_un','Law';'Dhat','Dhat_';'ks','ks_sel';'phi','phi_sel';'s','s_';'outside','out_num'; ...
   'xi','xi_';'z','z_';'Dprev','Dprev_';'dDf','dDf_';'env','env_'; ...
   'lam_prev','lam_prev_';'e_prev','e_prev_';'Dtil_env','env_next';'lam_k','lam_k'}, {
  'Constant','Vref',{},{'Value','P.vref'}
  'Sum','e',{'vdc_m','Vref'},{'Inputs','+-'}
  'Gain','cv_xi',{'xi_'},{'Gain','P.cv'}
  'Gain','cv_e',{'e'},{'Gain','P.cv'}
  'Sum','s_',{'e','cv_xi'},{'Inputs','++'}
  % observer bandwidth. P.lk nonzero: lam_k = min(lambda + lk*max(env(k-1) - leth, 0), lmax) (laws 8, 9); P.lk = 0: lam_k = lambda
  'Constant','lk',{},{'Value','P.lk'}
  'Constant','leth',{},{'Value','P.leth'}
  'Constant','lmax',{},{'Value','P.lmax'}
  'Sum','env_over',{'env_','leth'},{'Inputs','+-'}
  'MinMax','env_pos',{'env_over','Zero'},{'Function','max','Inputs','2'}
  'Product','lam_inc',{'lk','env_pos'},{'Inputs','**'}
  'Sum','lam_raw',{'lambda','lam_inc'},{'Inputs','++'}
  'MinMax','lam_cap',{'lam_raw','lmax'},{'Function','min','Inputs','2'}
  % first-order filter (P.ltau > 0): lam_k = lam_k(k-1) + (Ts/ltau)*(lam_cap - lam_k(k-1)); P.ltau = 0: factor P.lam_kf = 1, no filter
  'Sum','lam_err',{'lam_cap','lam_prev_'},{'Inputs','+-'}
  'Gain','lam_filt_gain',{'lam_err'},{'Gain','P.lam_kf'}
  'Sum','lam_filt',{'lam_prev_','lam_filt_gain'},{'Inputs','++'}
  'Switch','lam_k',{'lam_filt','lk','lambda'},{'Criteria','u2 ~= 0'}
  % disturbance observer: Dhat = z + lam_k*e
  'Product','lam_e',{'lam_k','e'},{'Inputs','**'}
  % bumpless change of lam_k: z_eff = z + (lam_k(k-1) - lam_k)*e, with e the present sample (laws 8, 9) or the previous one (P.lk = 0)
  'UnitDelay','lam_prev_',{'lam_k'},{'InitialCondition','IC.lam_prev','SampleTime',Ts}
  'UnitDelay','e_prev_',{'e'},{'InitialCondition','IC.e_prev','SampleTime',Ts}
  'Sum','dlam',{'lam_prev_','lam_k'},{'Inputs','+-'}
  'Switch','e_corr',{'e','lk','e_prev_'},{'Criteria','u2 ~= 0'}
  'Product','z_corr',{'dlam','e_corr'},{'Inputs','**'}
  'Sum','z_eff',{'z_','z_corr'},{'Inputs','++'}
  'Sum','Dhat_',{'z_eff','lam_e'},{'Inputs','++'}
  'Gain','u_over_C',{'u_sat'},{'Gain','1/P.Cdc_nom'}
  'Sum','z_in',{'z_eff','u_over_C','lam_e'},{'Inputs','+++'}
  'Product','lam_z_in',{'lam_k','z_in'},{'Inputs','**'}
  'Gain','Ts_z',{'lam_z_in'},{'Gain','P.Ts'}
  'Sum','z_next',{'z_eff','Ts_z'},{'Inputs','+-'}
  'UnitDelay','z_',{'z_next'},{'InitialCondition','IC.z','SampleTime',Ts}
  % estimate |D~| from dDhat/dt = lambda*D~: filter, envelope, adaptive gain
  'UnitDelay','Dprev_',{'Dhat_'},{'InitialCondition','IC.Dprev','SampleTime',Ts}
  'Sum','dDhat',{'Dhat_','Dprev_'},{'Inputs','+-'}
  'Gain','inv_Ts',{'dDhat'},{'Gain','1/P.Ts'}
  'Sum','dDf_err',{'inv_Ts','dDf_'},{'Inputs','+-'}
  'Gain','k_tauf',{'dDf_err'},{'Gain','P.Ts/P.tau_f'}
  'Sum','dDf_next',{'dDf_','k_tauf'},{'Inputs','++'}
  'UnitDelay','dDf_',{'dDf_next'},{'InitialCondition','IC.dDf','SampleTime',Ts}
  'Abs','abs_dDf',{'dDf_next'},{}
  'Product','Dtil_est',{'abs_dDf','lam_k'},{'Inputs','*/'}
  'Gain','env_decay',{'env_'},{'Gain','exp(-P.Ts/P.tau_env)'}
  'MinMax','env_next',{'Dtil_est','env_decay'},{'Function','max','Inputs','2'}
  'UnitDelay','env_',{'env_next'},{'InitialCondition','IC.env','SampleTime',Ts}
  'Gain','beta_env',{'env_next'},{'Gain','P.beta'}
  'Constant','k_min',{},{'Value','P.k_min'}
  'Sum','ks_adapt',{'k_min','beta_env'},{'Inputs','++'}
  % boundary layer: P.phi0 nonzero: fixed phi0 (DOB-AG); P.phi0 = 0: scaled layer ks/k' (law of release V1.0)
  'Gain','phi_scaled',{'ks_adapt'},{'Gain','P.phi/P.ks'}
  'Constant','phi0',{},{'Value','P.phi0'}
  'Switch','phi_adapt',{'phi0','phi0','phi_scaled'},{'Criteria','u2 ~= 0'}
  'Constant','ks_fix',{},{'Value','P.ks'}
  'Constant','phi_fix',{},{'Value','P.phi'}
  'Constant','ctrl_id',{},{'Value','P.ctrl_id'}
  'Constant','Four',{},{'Value','4'}
  'RelationalOperator','is_adapt',{'ctrl_id','Four'},{'Operator','=='}
  'Switch','ks_sel',{'ks_adapt','is_adapt','ks_fix'},{'Criteria','u2 ~= 0'}
  'Switch','phi_sel',{'phi_adapt','is_adapt','phi_fix'},{'Criteria','u2 ~= 0'}
  % sliding term inside the boundary layer
  'Product','s_over_phi',{'s_','phi_sel'},{'Inputs','*/'}
  'Saturate','sat',{'s_over_phi'},{'UpperLimit','1','LowerLimit','-1'}
  'Product','ks_sat',{'ks_sel','sat'},{'Inputs','**'}
  'Sum','smc_sum',{'Dhat_','cv_e','ks_sat'},{'Inputs','---'}
  'Gain','Law_SMC',{'smc_sum'},{'Gain','P.Cdc_nom'}
  % PI and disturbance-compensated PI (same poles -cv, -k')
  'Gain','Kp_e',{'e'},{'Gain','P.cv + P.ks/P.phi'}
  'Gain','Ki_xi',{'xi_'},{'Gain','P.cv*P.ks/P.phi'}
  'Sum','pi_sum',{'Kp_e','Ki_xi'},{'Inputs','--'}
  'Gain','Law_PI',{'pi_sum'},{'Gain','P.Cdc_nom'}
  'Sum','dobpi_sum',{'pi_sum','Dhat_'},{'Inputs','+-'}
  'Gain','Law_DOBPI',{'dobpi_sum'},{'Gain','P.Cdc_nom'}
  'MultiPortSwitch','Law',{'ctrl_id','Law_PI','Law_DOBPI','Law_SMC','Law_SMC'},{'Inputs','4'}
  % saturation
  'MinMax','u_hi',{'Law','u_max'},{'Function','min','Inputs','2'}
  'MinMax','u_sat',{'u_hi','u_min'},{'Function','max','Inputs','2'}
  % conditional integration (anti-windup)
  'Sum','du',{'Law','u_sat'},{'Inputs','+-'}
  'Product','du_e',{'du','e'},{'Inputs','**'}
  'Constant','Zero',{},{'Value','0'}
  'RelationalOperator','not_sat',{'du','Zero'},{'Operator','=='}
  'RelationalOperator','unwinding',{'du_e','Zero'},{'Operator','>'}
  'Logic','aw_ok',{'not_sat','unwinding'},{'Operator','OR','Inputs','2'}
  'Abs','abs_s',{'s_'},{}
  'RelationalOperator','outside_',{'abs_s','phi_sel'},{'Operator','>'}
  'Logic','inside_',{'outside_'},{'Operator','NOT'}
  % P.cond_int = 1: integrate only inside the layer (adaptive-gain laws); 0: not applied (DO-SMC)
  'Constant','cond_int',{},{'Value','P.cond_int'}
  'RelationalOperator','no_cond',{'cond_int','Zero'},{'Operator','=='}
  'Logic','layer_ok',{'inside_','no_cond'},{'Operator','OR','Inputs','2'}
  'Logic','int_ok',{'aw_ok','layer_ok'},{'Operator','AND','Inputs','2'}
  'Gain','Ts_e',{'e'},{'Gain','P.Ts'}
  'Sum','xi_plus',{'xi_','Ts_e'},{'Inputs','++'}
  'Switch','xi_next',{'xi_plus','int_ok','xi_'},{'Criteria','u2 ~= 0'}
  'UnitDelay','xi_',{'xi_next'},{'InitialCondition','IC.xi','SampleTime',Ts}
  % count samples outside the layer (meaningful only for ctrl_id 3 and 4)
  'Constant','C1',{},{'Value','1'}
  'Switch','out_num',{'C1','outside_','Zero'},{'Criteria','u2 ~= 0'}});

%--------------------------------------- Power allocation battery / supercapacitor
sub(mdl, 'Power_Allocation', {'vdc_m','u','vb_m','vsc_m','tau_b','vsc_ref','Pb_max','Psc_dis','Psc_ch'}, ...
  {'iLb_ref','ib_ref';'iLsc_ref','isc_ref';'Pbf','Pbf_';'P_rec','Prec';'P_star','P_star'}, {
  'Product','P_star',{'vdc_m','u'},{'Inputs','**'}
  'Sum','lpf_err',{'P_star','Pbf_'},{'Inputs','+-'}
  'Gain','Ts_lpf',{'lpf_err'},{'Gain','P.Ts'}
  'Product','lpf_inc',{'Ts_lpf','tau_b'},{'Inputs','*/'}
  'Sum','Pbf_next',{'Pbf_','lpf_inc'},{'Inputs','++'}
  'UnitDelay','Pbf_',{'Pbf_next'},{'InitialCondition','IC.Pbf','SampleTime',Ts}
  'Product','vref2',{'vsc_ref','vsc_ref'},{'Inputs','**'}
  'Product','vsc2',{'vsc_m','vsc_m'},{'Inputs','**'}
  'Sum','dv2',{'vref2','vsc2'},{'Inputs','+-'}
  'Gain','kE_E',{'dv2'},{'Gain','P.kE*0.5*P.Csc'}
  'Saturate','Prec',{'kE_E'},{'UpperLimit','P.Prec_max','LowerLimit','-P.Prec_max'}
  'Sum','Pb_raw',{'Pbf_next','Prec'},{'Inputs','++'}
  'Gain','Pb_min',{'Pb_max'},{'Gain','-1'}
  'Gain','Psc_min',{'Psc_ch'},{'Gain','-1'}
  'MinMax','Pb1_hi',{'Pb_raw','Pb_max'},{'Function','min','Inputs','2'}
  'MinMax','Pb1',{'Pb1_hi','Pb_min'},{'Function','max','Inputs','2'}
  'Sum','Psc_raw',{'P_star','Pb1'},{'Inputs','+-'}
  'MinMax','Psc_hi',{'Psc_raw','Psc_dis'},{'Function','min','Inputs','2'}
  'MinMax','Psc',{'Psc_hi','Psc_min'},{'Function','max','Inputs','2'}
  'Sum','Pb_rest',{'P_star','Psc'},{'Inputs','+-'}
  'MinMax','Pb_hi',{'Pb_rest','Pb_max'},{'Function','min','Inputs','2'}
  'MinMax','Pb',{'Pb_hi','Pb_min'},{'Function','max','Inputs','2'}
  'Product','ib_ref',{'Pb','vb_m'},{'Inputs','*/'}
  'Product','isc_ref',{'Psc','vsc_m'},{'Inputs','*/'}});

%------------------------------------------------ Two inner current loops
current_loop(mdl, 'Current_Loop_Battery', 'P.Lb_nom', 'IC.ib_int', Ts);
current_loop(mdl, 'Current_Loop_SC',      'P.Lsc_nom','IC.isc_int', Ts);

%------------------------------- Statistics at every sample Ts on the true signals
sub(mdl, 'Statistics', {'vdc','iLb','u','u_un','outside','P_star'}, ...
  {'emax','emax_';'sum_e2','se2_';'n_sat','nsat_';'n_out','nout_';'sum_ib2','sib2_';'sum_Ps','sPs_'}, {
  'ZeroOrderHold','Zv',{'vdc'},{'SampleTime',Ts}
  'ZeroOrderHold','Zi',{'iLb'},{'SampleTime',Ts}
  'Constant','Vref',{},{'Value','P.vref'}
  'Sum','e',{'Zv','Vref'},{'Inputs','+-'}
  'Abs','abs_e',{'e'},{}
  'MinMax','emax_n',{'abs_e','emax_'},{'Function','max','Inputs','2'}
  'UnitDelay','emax_',{'emax_n'},{'InitialCondition','IC.emax','SampleTime',Ts}
  'Product','e2',{'e','e'},{'Inputs','**'}
  'Sum','se2_n',{'e2','se2_'},{'Inputs','++'}
  'UnitDelay','se2_',{'se2_n'},{'InitialCondition','IC.sum_e2','SampleTime',Ts}
  'Sum','du',{'u','u_un'},{'Inputs','+-'}
  'Abs','abs_du',{'du'},{}
  'Constant','Tol',{},{'Value','1e-9'}
  'Constant','C1',{},{'Value','1'}
  'Constant','C0',{},{'Value','0'}
  'RelationalOperator','is_sat',{'abs_du','Tol'},{'Operator','>'}
  'Switch','sat_num',{'C1','is_sat','C0'},{'Criteria','u2 ~= 0'}
  'Sum','nsat_n',{'sat_num','nsat_'},{'Inputs','++'}
  'UnitDelay','nsat_',{'nsat_n'},{'InitialCondition','IC.n_sat','SampleTime',Ts}
  'Sum','nout_n',{'outside','nout_'},{'Inputs','++'}
  'UnitDelay','nout_',{'nout_n'},{'InitialCondition','IC.n_out','SampleTime',Ts}
  'Product','ib2',{'Zi','Zi'},{'Inputs','**'}
  'Sum','sib2_n',{'ib2','sib2_'},{'Inputs','++'}
  'UnitDelay','sib2_',{'sib2_n'},{'InitialCondition','IC.sum_ib2','SampleTime',Ts}
  'Sum','sPs_n',{'P_star','sPs_'},{'Inputs','++'}
  'UnitDelay','sPs_',{'sPs_n'},{'InitialCondition','IC.sum_Ps','SampleTime',Ts}});

%------------- Diagnostics (no feedback into the controller)
sub(mdl, 'Diagnostics', {'vdc','dvdc','u','u_un','Dhat','ks'}, ...
  {'D_true','D_true_';'reach_ratio','ratio';'level','lvl3'}, {
  'ZeroOrderHold','Zv',{'vdc'},{'SampleTime',Ts}
  'ZeroOrderHold','Zd',{'dvdc'},{'SampleTime',Ts}
  'Gain','u_C',{'u'},{'Gain','1/P.Cdc_nom'}
  'Sum','D_true_',{'Zd','u_C'},{'Inputs','+-'}
  'Sum','D_til',{'D_true_','Dhat'},{'Inputs','+-'}
  'Abs','abs_Dtil',{'D_til'},{}
  'Constant','Eps',{},{'Value','1e-9'}
  'MinMax','den',{'abs_Dtil','Eps'},{'Function','max','Inputs','2'}
  'Product','ratio',{'ks','den'},{'Inputs','*/'}
  'Constant','Vref',{},{'Value','P.vref'}
  'Sum','e',{'Zv','Vref'},{'Inputs','+-'}
  'Abs','abs_e',{'e'},{}
  'Constant','Lim1',{},{'Value','0.01*P.vref'}
  'Constant','Lim3',{},{'Value','0.5*P.vref'}
  'Constant','L0',{},{'Value','0'}
  'Constant','L1',{},{'Value','1'}
  'Constant','L2',{},{'Value','2'}
  'Constant','L3',{},{'Value','3'}
  'Sum','du',{'u','u_un'},{'Inputs','+-'}
  'Abs','abs_du',{'du'},{}
  'RelationalOperator','is1',{'abs_e','Lim1'},{'Operator','>'}
  'RelationalOperator','is2',{'abs_du','Eps'},{'Operator','>'}
  'RelationalOperator','is3',{'abs_e','Lim3'},{'Operator','>'}
  'Switch','lvl1',{'L1','is1','L0'},{'Criteria','u2 ~= 0'}
  'Switch','lvl2',{'L2','is2','lvl1'},{'Criteria','u2 ~= 0'}
  'Switch','lvl3',{'L3','is3','lvl2'},{'Criteria','u2 ~= 0'}});

%---------------------------------------------------------------- Top level
T1 = 'Tier1_Voltage_Controller:'; PL = 'HESS_Plant:'; M = 'Measurement:'; T2 = 'Tier2_Supervisor:';
LM = 'Power_Limits:'; AL = 'Power_Allocation:'; CB = 'Current_Loop_Battery:'; CS = 'Current_Loop_SC:'; ST = 'Statistics:'; DG = 'Diagnostics:';
top = {
  '','Load_Power',{},{}
  '','Tier2_Supervisor',{},{}
  '','HESS_Plant',{'Delay_db','Delay_dsc','Load_Power:P_L'},{}
  '','Measurement',{[PL 'vdc'],[PL 'iLb'],[PL 'iLsc'],[PL 'vb_t'],[PL 'vsc_t']},{}
  '','Power_Limits',{[M 'vdc_m'],[M 'vb_m'],[M 'vsc_m']},{}
  '','Tier1_Voltage_Controller',{[M 'vdc_m'],[T2 'lambda'],[LM 'u_max'],[LM 'u_min']},{}
  '','Power_Allocation',{[M 'vdc_m'],[T1 'u'],[M 'vb_m'],[M 'vsc_m'],[T2 'tau_b'],[T2 'vsc_ref'],[LM 'Pb_max'],[LM 'Psc_dis'],[LM 'Psc_ch']},{}
  '','Current_Loop_Battery',{[AL 'iLb_ref'],[M 'iLb_m'],[M 'vb_m'],[M 'vdc_m']},{}
  '','Current_Loop_SC',{[AL 'iLsc_ref'],[M 'iLsc_m'],[M 'vsc_m'],[M 'vdc_m']},{}
  '','Statistics',{[PL 'vdc'],[PL 'iLb'],[T1 'u'],[T1 'u_un'],[T1 'outside'],[AL 'P_star']},{}
  '','Diagnostics',{[PL 'vdc'],[PL 'dvdc'],[T1 'u'],[T1 'u_un'],[T1 'Dhat'],[T1 'ks']},{}
  'UnitDelay','Delay_db',{[CB 'd']},{'InitialCondition','IC.db','SampleTime',Ts}
  'UnitDelay','Delay_dsc',{[CS 'd']},{'InitialCondition','IC.dsc','SampleTime',Ts}
  'Mux','LogMux',{[PL 'vdc'],[PL 'iLb'],[PL 'iLsc'],[PL 'vC'],[PL 'soc'],'Load_Power:P_L',[T1 'u'],[T1 'u_un'],[T1 'Dhat'],[T1 'ks'],[T1 'phi'],[T1 's'],[AL 'iLb_ref'],[AL 'iLsc_ref'],[AL 'P_rec'],'Delay_db','Delay_dsc', ...
     [PL 'vsc_t'],[PL 'vb_t'],[DG 'D_true'],[T1 'Dtil_env'],[DG 'reach_ratio'],[DG 'level'],[LM 'P_avail'],[AL 'P_star'],[T2 'tau_b'],[T2 'vsc_ref'],[T2 'lambda'],[T1 'lam_k']},{'Inputs','29'}
  'ToWorkspace','Log',{'LogMux'},{'VariableName','hess_log','SaveFormat','Array','MaxDataPoints','inf','Decimation','1','SampleTime',Ts}
  'Mux','StateMux',{[PL 'vdc'],[PL 'iLb'],[PL 'iLsc'],[PL 'vC'],[PL 'soc'],[T1 'xi'],[T1 'z'],[T1 'Dprev'],[T1 'dDf'],[T1 'env'],[AL 'Pbf'],[CB 'int'],[CS 'int'],'Delay_db','Delay_dsc',[ST 'emax'],[ST 'sum_e2'],[ST 'n_sat'],[ST 'n_out'],[ST 'sum_ib2'],[T1 'lam_prev'],[T1 'e_prev'],[ST 'sum_Ps']},{'Inputs','23'}
  'ToWorkspace','FinalState',{'StateMux'},{'VariableName','hess_state','SaveFormat','Array','MaxDataPoints','1','Decimation','1','SampleTime',Ts}
  'Scope','Scope_vdc',{[PL 'vdc']},{}};
if t2
  top{2,3} = {[ST 'sum_e2'],[ST 'n_sat'],[ST 'sum_Ps'],[T1 'z'],[T1 'lam_prev'],[T1 'e_prev'],[AL 'Pbf'],[T1 'env'],[PL 'vC'],[PL 'iLb'],[PL 'soc']};
  top(end+1,:) = {'ToWorkspace','T2State',{[T2 'state']},{'VariableName','hess_t2','SaveFormat','Array','MaxDataPoints','1','Decimation','1','SampleTime',Ts2}};
end
layout(mdl);                                         % place the blocks of each level before wiring
populate(mdl, top, true);

%------------------------------------------------------------ Solver and callback
set_param(mdl, 'SolverType','Fixed-step', 'Solver','ode4', 'FixedStep','P.Ts/P.n_sub', ...
  'StartTime','0', 'StopTime','T_STOP', 'ReturnWorkspaceOutputs','on', 'SaveTime','off', 'SaveOutput','off');
opt_param(mdl, 'EnableMultiTasking','off');       % newer releases
opt_param(mdl, 'SolverMode','SingleTasking');     % older releases
opt_param(mdl, 'PreLoadFcn','if ~exist(''P'',''var''), hess_default_workspace; end');
save_system(mdl, fullfile(fileparts(mfilename('fullpath')), [mdl '.slx']));
fprintf('Created %s.slx\n', mdl);
end

% =====================================================================
function current_loop(mdl, name, L, ic, Ts)
sub(mdl, name, {'i_ref','i_m','v_in','vdc_m'}, {'d','d_sat';'int','I_'}, {
  'Sum','err',{'i_ref','i_m'},{'Inputs','+-'}
  'Gain','Kp',{'err'},{'Gain',[L '*P.wci']}
  'Sum','vL',{'Kp','I_'},{'Inputs','++'}
  'Sum','v_sw',{'v_in','vL'},{'Inputs','+-'}
  'Product','ratio',{'v_sw','vdc_m'},{'Inputs','*/'}
  'Constant','One',{},{'Value','1'}
  'Sum','d_un',{'One','ratio'},{'Inputs','+-'}
  'Saturate','d_sat',{'d_un'},{'UpperLimit','P.dmax','LowerLimit','0'}
  'RelationalOperator','not_sat',{'d_sat','d_un'},{'Operator','=='}
  'Gain','Ki_Ts',{'err'},{'Gain',[L '*P.wci*P.wci/P.ki_ratio*P.Ts']}
  'Sum','I_plus',{'I_','Ki_Ts'},{'Inputs','++'}
  'Switch','I_next',{'I_plus','not_sat','I_'},{'Criteria','u2 ~= 0'}
  'UnitDelay','I_',{'I_next'},{'InitialCondition',ic,'SampleTime',Ts}});
end

function sub(mdl, name, ins, outs, blocks)
% Create a subsystem: ins = input port names; outs = {output port names, source block}
sys = [mdl '/' name];
add_block('built-in/SubSystem', sys);
Simulink.SubSystem.deleteContents(sys);              % make sure the subsystem is empty in every release
for i = 1:numel(ins)
  add_block('built-in/Inport', [sys '/' ins{i}], 'Port', num2str(i));
end
nb = size(blocks, 1);
for i = 1:size(outs, 1)
  add_block('built-in/Outport', [sys '/' outs{i,1} '_out'], 'Port', num2str(i));
end
populate(sys, blocks, false);
for i = 1:size(outs, 1)
  add_line(sys, port(sys, outs{i,2}), [outs{i,1} '_out/1'], 'autorouting','on');
end
tidy(sys);
end

function populate(sys, blocks, is_top)
% blocks = {type, name, {sources of the inputs}, {parameters}}. Blocks are created first, wired afterwards.
for i = 1:size(blocks, 1)
  if ~isempty(blocks{i,1})
    x = 40 + 130*mod(i-1, 8); y = 40 + 80*floor((i-1)/8);
    prm = blocks{i,4}; w = 55; h = 35;
    if is_top, [x, y, w, h] = place(blocks{i,2}); end
    if strcmp(blocks{i,1}, 'Sum'), prm = [prm, {'IconShape','rectangular'}]; end %#ok<AGROW>
    lib = blocks{i,1}; if ~any(lib == '/'), lib = ['built-in/' lib]; end
    add_block(lib, [sys '/' blocks{i,2}], 'Position', [x y x+w y+h], prm{:});
  end
end
for i = 1:size(blocks, 1)
  src = blocks{i,3};
  for j = 1:numel(src)
    add_line(sys, port(sys, src{j}), sprintf('%s/%d', blocks{i,2}, j), 'autorouting','on');
  end
end
end

function p = port(sys, ref)
% 'Block' -> 'Block/1'; 'Block/3' unchanged; 'Subsystem:signal' -> 'Subsystem/n'
c = strfind(ref, ':');
if ~isempty(c)
  s = ref(1:c-1);
  n = get_param([sys '/' s '/' ref(c+1:end) '_out'], 'Port');
  p = [s '/' n];
elseif any(ref == '/')
  p = ref;
else
  p = [ref '/1'];
end
end

function opt_param(mdl, name, val)
try
  set_param(mdl, name, val);
catch err
  fprintf('Skipped parameter %s (%s)\n', name, err.message);
end
end

function tidy(sys)
% Automatic arrangement if this MATLAB release supports it (no effect on the results)
try
  Simulink.BlockDiagram.arrangeSystem(sys);
catch
end
end

function [x, y, w, h, col] = place(name)
% Position and colour of the top-level blocks: signals run left to right, feedback in the lower row
T = {'Tier2_Supervisor',60,60,190,250,'[0.85 0.92 1.00]'; 'Power_Limits',60,390,190,150,'[1.00 0.95 0.80]'
  'Tier1_Voltage_Controller',360,60,210,480,'[0.85 0.95 0.85]'; 'Power_Allocation',690,60,200,340,'[1.00 0.95 0.80]'
  'Current_Loop_Battery',1010,60,180,120,'[0.95 0.88 0.95]'; 'Current_Loop_SC',1010,260,180,120,'[0.95 0.88 0.95]'
  'Delay_db',1260,105,45,35,'white'; 'Delay_dsc',1260,305,45,35,'white'; 'Load_Power',1010,460,180,70,'[0.92 0.92 0.92]'
  'HESS_Plant',1400,60,190,380,'[0.92 0.92 0.92]'; 'Measurement',690,640,200,170,'[0.92 0.92 0.92]'
  'Statistics',1720,60,170,190,'white'; 'Diagnostics',1720,310,170,190,'white'
  'LogMux',2020,60,8,620,'black'; 'Log',2110,350,90,35,'white'; 'StateMux',2020,730,8,520,'black'; 'FinalState',2110,970,90,35,'white'
  'Scope_vdc',1720,560,40,40,'white'; 'T2State',360,600,90,35,'white'};
k = find(strcmp(T(:,1), name)); [x, y, w, h, col] = T{k,2:6}; %#ok<FNDSB>
end

function layout(mdl)
b = {'Tier2_Supervisor','Power_Limits','Tier1_Voltage_Controller','Power_Allocation','Current_Loop_Battery','Current_Loop_SC', ...
  'Load_Power','HESS_Plant','Measurement','Statistics','Diagnostics'};
for i = 1:numel(b)
  [x, y, w, h, col] = place(b{i});
  opt_param([mdl '/' b{i}], 'Position', [x y x+w y+h]);
  opt_param([mdl '/' b{i}], 'BackgroundColor', col);
end
end
