"""Tập kiểm tra, chạy một lần sau khi khóa lock.json. Chỉ tiêu chính: max|e| (3 hạt, ghép cặp). Báo cáo mọi phương pháp."""
from r1_common import *
M={k:tuple(v) for k,v in json.load(open("lock.json")).items()}
IT=[("us06",1.0),("us06",1.1),("wltc_high_3b",1.0),("wltc_extrahigh_3",1.0),("wltc_extrahigh_3",1.2)]
def Q(n,it,s): c,o,l=M[n]; return {"ctrl":c,"item":it[0],"scale":it[1],"lam":l,"seed":s,"ov":o}
if __name__=="__main__": run_all([Q(n,i,s) for s in (101,102,103) for n in M for i in IT],"x9_test")
