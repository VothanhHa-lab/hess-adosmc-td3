"""Parameter selection: training cycle NREL13, window 175.89-229.89 s, noise seed 101. Keep RMS du <= 1.02 x (scaled-layer A-DO-SMC of release V1.0, lam = 250) and no saturation; take the smallest max|e|. Output: x4.jsonl, sel.json"""
import json
from x2 import *
R=lambda k:{"phi":.5,"ks":.5*k}
F={}
F["DOB-PI"]=[(5,R(k),l) for k in (120,160,200,240,300,350,400,450,500) for l in (60.,100.,150.,200.,250.,300.,350.,400.,500.)]
F["DOB-PI, second-order NDO"]=[(5,{**R(k),"obs2":1,"obs_z":z},l) for k in (120,160,200,240,300,400) for z in (.7,1.) for l in (40.,60.,80.,100.,125.,150.,200.,250.)]
F["Varying gain, fixed observer"]=[(3,{"phi0":p},l) for p in (1.5,1.75,2.,2.25,2.5,3.) for l in (60.,100.,150.,200.,250.,300.)]
F["Scaled layer + adaptive observer"]=[(3,{"lk":a,"leth":th,"lmax":800.},l) for a in (1.,2.,3.,4.,6.) for th in (400.,500.) for l in (40.,60.,100.,150.,250.)]
F["Varying gain + adaptive observer"]=[(3,{"phi0":p,"lk":a,"leth":th,"lmax":800.},l) for p in (1.25,1.5,1.75,2.) for a in (2.,3.,4.,6.) for th in (400.,500.) for l in (40.,60.,100.)]
if __name__=="__main__":
    t=time.time(); done=run_all([K(3,{},250.)]+[K(c,o,l) for v in F.values() for c,o,l in v],"x4"); b=done[key(K(3,{},250.))]; print("s",time.time()-t); print("scaled layer",b["max_dev_V"],b["rms_du_A"])
    sel={}
    for n,v in F.items():
        ok=sorted(((r["max_dev_V"],r["rms_du_A"],r["rms_e_V"],c) for c in v for r in [done[key(K(*c))]] if r["status"]=="ok" and r["sat_frac"]==0 and r["rms_du_A"]<=1.02*b["rms_du_A"]),key=lambda x:x[0])
        print(n,len(v),len(ok)); [print("   %.3f V  du %.3f  rms %.4f"%x[:3],x[3]) for x in ok[:3]]; sel[n]=ok[0][3]
    json.dump(sel,open("sel.json","w"),ensure_ascii=False)
