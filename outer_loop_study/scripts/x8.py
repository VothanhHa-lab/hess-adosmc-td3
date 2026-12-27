"""MPC, DO-ASMC, DO-SMC: same NREL13 window, seed 101 and RMS du budget as x4; lam is a free parameter. Output: x8.jsonl, sel8.json"""
import itertools
from x4 import *
G={}
G["MPC"]=[(2,R(k),l) for k in (120,160,200,240,300,350,400,450) for l in (60.,100.,150.,200.,250.,300.,400.)]
G["DO-SMC"]=[(1,{"ks":ks,"phi":ph,"ci_dosmc":1},l) for ks in (600.,1200.,2600.) for ph in (2.5,5.,10.) for l in (100.,250.,300.)]
G["DO-ASMC"]=[(4,{"as_eps":e,"as_gam":g,"phi0":ph,"as_kmax":km,"as_taus":.002},l) for e,g,ph,km,l in itertools.product((.125,.25,.5),(3e3,1e4,3e4),(1.,1.5,2.),(1200.,2600.),(100.,150.,250.))]
if __name__=="__main__":
    t=time.time(); b0=K(3,{},250.); d=run_all([b0]+[K(*c) for v in G.values() for c in v],"x8"); B=d[key(b0)]["rms_du_A"]; sel={}
    for n,v in G.items():
        ok=sorted(((r["max_dev_V"],r["rms_du_A"],r["rms_e_V"],c) for c in v for r in [d[key(K(*c))]] if r["status"]=="ok" and r["sat_frac"]==0 and r["rms_du_A"]<=1.02*B),key=lambda x:x[0])
        print(n,len(ok),"/",len(v)); [print("  ",x) for x in ok[:3]]; sel[n]=ok[0][3] if ok else None
    json.dump(sel,open("sel8.json","w")); print("s",time.time()-t)
