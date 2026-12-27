from m import M
from x2 import *
V={"nominal":({},1.),"load x1.2":({},1.2),"true Cdc -20%":({"Cdc":4.7e-3*.8},1.),"true Cdc +20%":({"Cdc":4.7e-3*1.2},1.),"voltage noise x2":({"sig_v":.4},1.),"current loop: wci/2":({"wci":2513.},1.),"no noise":({"sig_v":0.,"sig_i":0.},1.)}
S=(101,102,103)
def Q(n,v,s):
    c,o,l=M[n]; ov,sc=V[v]; return {**J(c,{**o,**ov},l,"NREL13",sc,s),"win":WIN}
if __name__=="__main__":
    d=run_all([Q(n,v,s) for n in M for v in V for s in S],"x6")
    print("mean of 3 seeds: max|e| / RMS du  ",list(V))
    for n in M:
        o=[]
        for v in V:
            r=[d[key(Q(n,v,s))] for s in S]; bad=any(x["status"]!="ok" or x["sat_frac"]>0 for x in r); o.append("%.3f/%.2f%s"%(np.mean([x["max_dev_V"] for x in r]),np.mean([x["rms_du_A"] for x in r]),"*" if bad else ""))
        print(f"{n:28s}","  ".join(o))
