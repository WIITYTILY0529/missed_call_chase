import sys; sys.path.insert(0,"scripts")
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import check_same_pa as c

def job(args):
    name,num,eff,gs,es=args
    c.SETUP=dict(S,game_sd=S["game_sd"]*gs,edge_sd=S["edge_sd"]*es)
    grab={}
    class Stop(Exception): pass
    class M(c.SamePA):
        def __init__(self,x,label): grab["x"]=x; super().__init__(x,label); grab["m"]=self; raise Stop
    old=c.SamePA; c.SamePA=M
    keep=c.expose
    def ex(d):
        d=keep(d); pa=d["pa"].to_numpy(); m=d["margin"].to_numpy(); t=(d["swing"].to_numpy()==0)&~d["called_strike"].to_numpy(bool)
        st=np.flatnonzero(np.r_[True,pa[1:]!=pa[:-1]]); rp=np.repeat(np.arange(len(st)),np.diff(np.r_[st,len(d)]))
        for nm,f in (("took",t&(m>1)),("near",t&(m>1)&(m<=3))):
            k=np.cumsum(f)-f; d[nm]=k-k[st][rp]>0
        return d
    c.expose=ex
    try: c.simulate((num,eff))
    except Stop: pass
    finally: c.SamePA=old; c.expose=keep
    x,m=grab["x"],grab["m"]; m.set_swings(x["swing"]); r=x["p"].to_numpy()-m.expected(); e=x["status"].to_numpy()>0
    o={"case":name,"effect":eff,"own_average":r[e].mean()-r[~e].mean()}
    for nm in ("took","near"):
        k=x[nm].to_numpy()&~e; o["after_"+nm+"_ball"]=r[e].mean()-r[k].mean(); o["n_"+nm]=k.sum()
    return o
def init(s):
    global S; S=s
if __name__=="__main__":
    s,_=c.prepare()
    jobs=[(n,i,e,g,d) for n,g,d,e in (("as estimated",1,1,0.),("as estimated",1,1,.01),("no day-to-day",0,1,0.)) for i in range(3)]
    with ProcessPoolExecutor(4,initializer=init,initargs=(s,)) as p: r=pd.DataFrame(p.map(job,jobs))
    k=["own_average","after_took_ball","after_near_ball"]; r[k]*=100
    print(r.groupby(["case","effect"])[k+["n_took","n_near"]].mean().round(3).to_string()); print(r.groupby(["case","effect"])[k].std().round(3).to_string())
