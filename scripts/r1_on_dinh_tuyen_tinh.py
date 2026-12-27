"""Frozen-gain linear checks inside the layer: Eq. (27) with constant-power load, and the sampled loop (one-sample delay, optional current-loop lag)."""
import json, os, sys, yaml, numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C=yaml.safe_load(open(R+"/configs/nominal.yaml"))
v=lambda a,b: float(C[a][b]["value"])
cv,Cdc,vr,Ts,wc=v("control","cv"),v("plant","Cdc"),v("control","vref"),v("timing","Ts"),v("control","wci")
mu=lambda P: P/(Cdc*vr**2)
cont=lambda P,l,a: np.roots(np.polysub(np.poly([-l,-cv,-a]),[mu(P),0,0]))
def crit(l,a): return brentq(lambda P: cont(P,l,a).real.max(),1e3,5e6)
def rad(P,l,a,lag):
    # states e, xi, z, q=gu_{k-1}, [i = lagged gu]
    n=5 if lag else 4; A=np.zeros((n,n)); K=np.array([-(l+cv+a),-a*cv,-1.0]+[0]*(n-3))   # gu_k = K x
    if lag:
        M=expm(np.array([[mu(P),1,0],[0,-wc,wc],[0,0,0]])*Ts); A[0,0]=M[0,0];A[0,4]=M[0,1];A[0,3]=M[0,2]; A[4,4]=M[1,1];A[4,3]=M[1,2]
    else:
        M=expm(np.array([[mu(P),1],[0,0]])*Ts); A[0,0]=M[0,0];A[0,3]=M[0,1]
    A[1,1]=1;A[1,0]=Ts; A[2,2]=1-l*Ts;A[2,0]=-l*l*Ts;A[2]+=-l*Ts*K; A[3]=K
    return abs(np.linalg.eigvals(A)).max()
if __name__=="__main__":
    phi,ksm=float(sys.argv[1]),float(sys.argv[2]); amin=v("supervision","k_min")/phi; amax=ksm/phi
    out={"phi0":phi,"a_min":amin,"a_max":amax,"points":[]}
    for l in (100.,150.,250.,800.):
        for a in (amin,541./phi):
            r=cont(239e3,l,a); c=r[abs(r.imag)>1e-9]; out["points"].append({"lam":l,"a":a,"P_crit_kW":crit(l,a)/1e3,"poles_239":[str(np.round(x,1)) for x in r],"zeta_239":float(min(-c.real/abs(c))) if len(c) else 1.0}); print(out["points"][-1])
    L=np.linspace(100,800,71); Aa=np.linspace(amin,amax,60)
    for P in (0,239e3,262.9e3):
        for lag in (0,1):
            G=np.array([[rad(P,l,a,lag) for a in Aa] for l in L]); i=np.unravel_index(G.argmax(),G.shape); u=np.argwhere(G>=1)
            r={"P_kW":P/1e3,"lag":lag,"max":float(G.max()),"lam":L[i[0]],"a":Aa[i[1]],"unstable":len(u),"of":G.size,"lam_u":float(L[u[:,0]].max()) if len(u) else None,"a_u":float(Aa[u[:,1]].max()) if len(u) else None}
            out.setdefault("sampled",[]).append(r); print(r)
    if len(sys.argv)>3: json.dump(out,open(R+"/data/processed/r1_on_dinh_tuyen_tinh.json","w"),indent=1)
