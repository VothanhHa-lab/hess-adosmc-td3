"""Proposed law (phi0 = 1.75 V) at several observer gains: tier-1 metrics + reaching condition |D~| < ks at EVERY 50 us sample
(t > 0.2 s), fixed supervisor. Noisy seeds 101-103 and one noise-free run; test items and train cycles."""
import copy, json, os, sys, yaml, numpy as np
from multiprocessing import Pool
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.environ.get("HESS_SRC",R+"/src"))
from hess.cycles import cycle_profile
from hess.env import Episode
from hess.kernel_sup import LOG_COLS, NLOG
from hess.supervisors import FixedSupervisor
C=yaml.safe_load(open(R+"/configs/nominal.yaml")); OUT=R+"/data/processed/r1_tang1_chot.jsonl"
I={c:i for i,c in enumerate(LOG_COLS)}
TEST=[("us06",1.),("us06",1.1),("wltc_high_3b",1.),("wltc_extrahigh_3",1.),("wltc_extrahigh_3",1.2)]
TRAIN=[(c,1.) for c in ("NREL13","udds","hwfet","TSDC_tripno_42648_cycle")]
def f(j):
    it,sc,lam,sd,nz,xo=j; cfg=copy.deepcopy(C); cfg["control"]["lam"]["value"]=lam
    ov={"load_scale":sc,**xo,**({} if nz else {"sig_v":0.,"sig_i":0.})}
    ep=Episode(cfg,3,cycle_profile(it,cfg,R),sd,overrides=ov); ep.log_every=1; ep.log=np.full((ep.nchunk+4,NLOG),np.nan)
    sup=FixedSupervisor(cfg); sup.reset(); obs=ep.obs(); done=False; n=v=0; rmin=1e9; dstar=-1e9; km=0.; dm=0.
    while not done:
        th,_=sup.decide(obs,ep.info()); ep.ilog=0; obs,_,done,_=ep.step(th); L=ep.log[:ep.ilog]; L=L[L[:,I["t"]]>.2]
        if len(L):
            D=np.abs(L[:,I["Dtrue"]]-L[:,I["Dhat"]]); k=L[:,I["ks"]]; n+=len(L); v+=int((D>=k).sum())
            rmin=min(rmin,float((k/np.maximum(D,1e-9)).min())); dstar=max(dstar,float((D-(k-120.)).max())); km=max(km,float(k.max())); dm=max(dm,float(D.max()))
    s=ep.summary(); return {"ov":xo,"item":it,"scale":sc,"lam":lam,"seed":sd,"noise":nz,"n":n,"viol":v,"rmin":rmin,"dstar":dstar,"ks_max":km,"Dt_max":dm,**{q:s[q] for q in ("status","max_dev_V","rms_e_V","rms_du_A","sat_frac","outside_layer_n","ib_rms_A")}}
N=[(101,True),(102,True),(103,True),(101,False)]
SETS={"thu":[("us06",1.,150.,101,True,{})],
 "chot":[(i,sc,l,sd,nz,{}) for l in (150.,100.,250.,800.) for i,sc in TEST+TRAIN for sd,nz in N],
 "luat_cu":[(i,sc,l,sd,nz,{"phi0":0.}) for l in (250.,100.,800.) for i,sc in TEST+TRAIN for sd,nz in N],
 "thich_nghi_huan_luyen":[(i,sc,100.,sd,nz,{"phi0":1.5,"lk":4.,"leth":400.,"lmax":800.}) for i,sc in TRAIN for sd,nz in N]}   # needs HESS_SRC of code_ndo_thich_nghi
if __name__=="__main__":
    k=sys.argv[1]; J=SETS[k]
    with Pool(2) as p, open(OUT.replace("r1_tang1_chot","r1_tang1_chot_"+k),"w") as o:
        for r in p.imap_unordered(f,J,chunksize=1): o.write(json.dumps(r)+"\n"); o.flush()
