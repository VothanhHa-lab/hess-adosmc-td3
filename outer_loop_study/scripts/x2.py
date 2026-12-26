import time
from x1 import *
WIN={"t_start":175.89,"duration":54.0}
def K(c,o,l): return {**J(c,o,l),"win":WIN}
if __name__=="__main__":
    t=time.time(); C=cands()
    done=run_all([K(c,o,l) for c,o in C.values() for l in L],"x2"); print("s",time.time()-t); print(" "*18,L,"max|e| / RMS du")
    for n,(c,o) in C.items():
        print(f"{n:18s}"," ".join("%6.3f/%5.2f%s"%(r["max_dev_V"],r["rms_du_A"],"" if r["status"]=="ok" and r["sat_frac"]==0 else "*") for r in (done[key(K(c,o,l))] for l in L)))
