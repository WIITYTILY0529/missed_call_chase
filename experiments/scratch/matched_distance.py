"""Model-free check of the distance result: exact matching on count, taken pitch cell and current pitch cell."""
import numpy as np
from missed_call_chase.design import ROOT, SEASONS
from missed_call_chase.distance import BAND_NAMES, along_edge, pair_with_distance
from missed_call_chase.same_pa import analysed, load_all
d=load_all(ROOT,SEASONS); out=analysed(d)
out["now"]=(out.side_code*20+np.digitize(out.margin,[1,2,3,4,5,6,8,10,13,18]))*5+along_edge(out); out["count"]=out.balls*3+out.strikes
p=pair_with_distance(d,out,["count","now","swing"])
for b,name in enumerate(BAND_NAMES):
    q=p[p.band==b]; g=q.groupby(["cell","count","now","wrong"]).swing.agg(["mean","size"]).unstack().dropna(); w=g["size"][1]
    a,c=[(g["mean"][k]*w).sum()/w.sum() for k in (1,0)]
    print(f"{name:5s} in: after wrong {a:.4f} after ball {c:.4f} diff {100*(a-c):+.2f} matched {w.sum()/q.wrong.sum():.2f} n {int(w.sum())}")
