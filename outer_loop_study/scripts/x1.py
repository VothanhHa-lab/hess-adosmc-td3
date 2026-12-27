import sys,time
from r1_common import *
L=[100.,150.,250.,400.,600.,800.,1200.]
def J(c,ov,lam,item="NREL13",sc=1.0,seed=101): return {"ctrl":c,"item":item,"scale":sc,"lam":lam,"seed":seed,"ov":ov}
def cands():
    out={}
    for o in (0,1):
        O={"obs2":1,"obs_z":1.0} if o else {}
        t=" +RO" if o else ""
        for k in (240,400,750,1250): out[f"DOB-PI k{k}{t}"]=(5,{"phi":.5,"ks":.5*k,**O})
        out[f"A-DO-SMC{t}"]=(3,{"phi":.5,"ks":120.,**O})
        for p in (.35,.5,.7,1.,1.5): out[f"FL {p}{t}"]=(3,{"phi0":p,**O})
    return out
if __name__=="__main__":
    t=time.time(); print(one(J(3,{},250.,"us06" if 0 else "NREL13"))[1]["wall_s"],flush=True)
    C=cands(); done=run_all([J(c,o,l) for c,o in C.values() for l in L],"x1"); print("s",time.time()-t)
    for n,(c,o) in C.items():
        print(f"{n:18s}"," ".join("%6.3f/%5.2f%s"%(r["max_dev_V"],r["rms_du_A"],"" if r["status"]=="ok" and r["sat_frac"]==0 else "*") for r in (done[key(J(c,o,l))] for l in L)))
