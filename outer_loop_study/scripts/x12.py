"""Supplementary (not used for selection): every configuration of lock.json without measurement noise, five test cases."""
from x9 import *
def Z(n,it): q=Q(n,it,101); return {**q,"ov":{**q["ov"],"sig_v":0.,"sig_i":0.}}
if __name__=="__main__": run_all([Z(n,i) for n in M if n not in("NEW-nosat","NEW-lam40") for i in IT],"x12_sach",procs=2)
