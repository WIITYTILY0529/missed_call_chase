"""Model-free check of same_take: swing rates matched on count, taken pitch cell and current pitch cell."""
import numpy as np, pandas as pd
from missed_call_chase.design import ROOT, SEASONS, MARGIN_BINS
from missed_call_chase.same_pa import analysed, load_all
from missed_call_chase.same_take import find_events, pair
d=load_all(ROOT,SEASONS); out=analysed(d)
fine=np.r_[np.arange(0,6,0.5),6,7.5,9,12,18,np.inf]
out["now"]=out.side_code*100+np.digitize(out.margin,fine[1:-1],right=True); out["count"]=out.balls*3+out.strikes
p=pair(find_events(d),out,["batter","now","count","swing","margin","type_code"])
def matched(q,keys,label):
    g=q.groupby([*keys,"wrong"]).swing.agg(["mean","size"]).unstack().dropna(); w=g["size"][1]
    a,b=[(g["mean"][k]*w).sum()/w.sum() for k in (1,0)]
    print(f"{label:58s} after wrong {a:.4f}  after ball {b:.4f}  diff {100*(a-b):+.2f}  matched {w.sum()/q.wrong.sum():.3f}")
for s,n in ((1,"same edge"),(0,"other edges")):
    q=p[p.same==s]; matched(q,["cell","count","now"],n+": count, taken cell, current cell")
    matched(q,["cell","count","now","type_code"],n+": + pitch type")
    n1=q[q.pitch_number==q.event_pitch+1]; matched(n1,["cell","count","now"],n+": next pitch only")
q=p[p.same==1]; print(q.groupby("wrong").margin.mean().round(2).to_dict())
for lo,hi in ((0,1),(1,3),(3,6),(6,99)): matched(q[(q.margin>lo)&(q.margin<=hi)],["cell","count","now"],f"same edge, current pitch {lo}-{hi} in outside")
for c in range(12):
    r=q[q["count"]==c]
    if r.wrong.sum()>1000 and (r.wrong==0).sum()>1000: matched(r,["cell","now"],f"same edge, count {c//3}-{c%3}")
