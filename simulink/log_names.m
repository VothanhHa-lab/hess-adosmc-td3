function [L, S] = log_names()
% Column order of hess_log and hess_state in the model.
L = {'vdc','iLb','iLsc','vC','soc','P_L','u','u_un','Dhat','ks','phi','s','iLb_ref','iLsc_ref','P_rec','d_b','d_sc', ...
     'vsc_t','vb_t','D_true','Dtil_env','reach_ratio','level','P_avail','P_star','tau_b','vsc_ref','lambda','lam_k'};
S = {'vdc','iLb','iLsc','vC','soc','xi','z','Dprev','dDf','env','Pbf','ib_int','isc_int','db','dsc','emax','sum_e2','n_sat','n_out','sum_ib2','lam_prev','e_prev','sum_Ps'};
end
