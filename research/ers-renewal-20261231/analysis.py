import csv, json, math, pathlib, statistics, random, collections
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parent
R=ROOT/'results'
def read_csv(p):return list(csv.DictReader(p.open()))
def table():
    rows=[]
    for f in sorted(R.glob('*_trace.csv')):
        if '_aborted_' in f.name:continue
        for x in read_csv(f):
            for k in ('batch_size','rep','group_id','objects','bytes','evidence_bytes'):x[k]=int(x[k])
            for k in ('closure_ms','elapsed_ms'):x[k]=float(x[k])
            rows.append(x)
    return rows
def survival(t,a,b):return max(0.,min(1.,(b-t)/(b-a)))
def actual_stats(rows,summary):
    cases=collections.defaultdict(list)
    for r in rows:cases[(r['corpus'],r['implementation'],r['batch_size'],r['order'],r['rep'])].append(r)
    W={}
    for corp,c in summary.items():
        ref_k=64 if corp.startswith('cpython') else c['records']
        a=[max(y['elapsed_ms'] for y in x) for key,x in cases.items() if key[0]==corp and key[1]=='bc' and key[2]==ref_k and sum(z['objects'] for z in x)==c['records']]
        if a:W[corp]=statistics.median(a)
    outs=[]
    for key,x in cases.items():
        corp,mode,k,order,rep=key
        n=summary[corp]['records']
        if sum(y['objects'] for y in x)!=n or corp not in W:continue
        result={'corpus':corp,'implementation':mode,'batch_size':k,'order':order,'rep':rep,'objects':n,'groups':len(x),'total_ms':max(y['elapsed_ms'] for y in x),'total_evidence_bytes':sum(y['evidence_bytes'] for y in x),'median_group_ms':statistics.median(y['closure_ms'] for y in x),'reference_ms':W[corp]}
        for tag,(low,high) in {'early':(.2,.8),'mid':(.6,1.2),'late':(.9,1.5)}.items():
            a,b=W[corp]*low,W[corp]*high
            for field in ('objects','bytes'):
                d=sum(y[field] for y in x)
                result[f'{tag}_{field}']=sum(y[field]*survival(y['elapsed_ms'],a,b) for y in x)/d
        outs.append(result)
    return outs
def fit(rows):
    from scipy.optimize import least_squares
    a=[r for r in rows if r['corpus']=='govdocs-641' and r['implementation']=='bc']
    # Balance sizes so singleton prevalence cannot swamp the aggregate-cost fit. Primitive time positive.
    counts=collections.Counter(x['batch_size'] for x in a)
    X=np.array([[1,x['objects'],x['bytes']/1e6] for x in a]); y=np.array([x['closure_ms'] for x in a])
    weights=np.array([1/math.sqrt(counts[x['batch_size']]) for x in a])
    # Robust relative error stabilizes large/small groups; avoid zero.
    scale=np.maximum(y,1.)
    opt=least_squares(lambda beta: (X@beta-y)/scale*weights, np.array([1.,.01,3.]),bounds=([1e-4,1e-6,1e-6],[np.inf]*3),loss='soft_l1')
    return opt.x.tolist(),{'train_n':len(y),'train_median_absolute_relative_error':float(np.median(np.abs(X@opt.x-y)/scale))}
def grouped(order,k):
    return [order[i:i+k] for i in range(0,len(order),k)]
def group_score(groups,p,v,c,bounds):
    a,b=bounds;t=0.;s=0.
    for g in groups:
        t+=c+sum(p[i] for i in g);s+=sum(v[i] for i in g)*survival(t,a,b)
    return s/sum(v)
def fractional_upper(p,v,bounds):
    # Ignore per-batch closure cost and allow fractional divisible record reward, even at known D.
    a,b=bounds;z=sorted(range(len(p)),key=lambda i:-v[i]/p[i])
    t=0.;val=0.;area=0.;total=sum(v)
    for i in z:
        end=t+p[i];l=max(t,a);r=min(end,b)
        if r>l:area+=(r-l)*(val+v[i]*(((l+r)/2-t)/p[i]))
        val+=v[i];t=end
        if t>=b:break
    if t<b:area+=(b-max(a,t))*val
    return area/(b-a)/total
def beam_fixed_order(order,p,v,c,bounds,choices,width=16):
    # approximate DP: all candidate paths respect same fixed record order; prune dominated states,
    # retain a spread across completion times if Pareto frontier is larger than beam.
    n=len(order);pp=np.r_[0,np.cumsum([p[i] for i in order])];vv=np.r_[0,np.cumsum([v[i] for i in order])]
    total=float(vv[-1]);a,b=bounds
    states=[[] for _ in range(n+1)];states[0]=[(0.,0.,0)]
    for i in range(n+1):
        if not states[i]:continue
        # Collapse dominated time,reward pairs; all times monotone, reward nonnegative
        best=-1.;front=[]
        for t,s,k in sorted(states[i],key=lambda x:(x[0],-x[1])):
            if s>best+1e-12:front.append((t,s,k));best=s
        if len(front)>width:
            indices=np.linspace(0,len(front)-1,width,dtype=int)
            front=[front[j] for j in indices]
        if i==n:return max(s for t,s,k in front)/total
        for t,s,k in front:
            for size in set(choices+[n-i]):
                j=min(n,i+size)
                t2=t+c+float(pp[j]-pp[i]);s2=s+float(vv[j]-vv[i])*survival(t2,a,b)
                states[j].append((t2,s2,k+1))
        states[i]=[]
    raise RuntimeError("unreachable")
def exact_small(p,v,c,bounds,choices):
    # Exact variable-batch subset DP with state (mask, closure count); affine closing overhead.
    from functools import lru_cache
    from itertools import combinations
    n=len(p);full=(1<<n)-1
    ps=[0.]*(full+1);vs=ps.copy()
    for m in range(1,full+1):
        bit=m&-m;i=bit.bit_length()-1
        ps[m]=ps[m^bit]+p[i];vs[m]=vs[m^bit]+v[i]
    a,b=bounds
    @lru_cache(None)
    def dp(mask,k):
        if mask==full:return 0.
        rem=[i for i in range(n) if not mask>>i&1];best=-1.
        for size in set(min(len(rem),s) for s in choices+[len(rem)]):
            for ids in combinations(rem,size):
                g=sum(1<<i for i in ids);m=mask|g
                t=ps[m]+(k+1)*c
                best=max(best,vs[g]*survival(t,a,b)+dp(m,k+1))
        return best
    return dp(0,0)/sum(v)
def best_policies(corpus,manifest,beta):
    c,per,permb=beta; n=len(manifest);p=[per+permb*int(x['size'])/1e6 for x in manifest];bytes_=[max(1,int(x['size'])) for x in manifest]
    W=sum(p)+c;rg=random.Random(20261231);ids=list(range(n)); rows=[]; small=[]
    choices=[1,8,16,32,64,128,256];ks=choices+[n]
    for objective,v in [('count',[1]*n),('bytes',bytes_)]:
      orders={'FIFO':ids,'reverse':ids[::-1],'SPT':sorted(ids,key=lambda i:p[i]),'ratio':sorted(ids,key=lambda i:-v[i]/p[i]),'value':sorted(ids,key=lambda i:-v[i])}
      for win,(lo,hi) in {'early':(.2,.8),'mid':(.6,1.2),'late':(.9,1.5)}.items():
        bounds=(W*lo,W*hi)
        ub=fractional_upper(p,v,bounds)
        for k in ks:
            # Fixed membership target first (groups formed before ordering)
            fixed=grouped(ids,k)
            costs=lambda g:sum(p[i] for i in g)+c
            values=lambda g:sum(v[i] for i in g)
            fo={'FIFO':fixed,'reverse':fixed[::-1],'SPT':sorted(fixed,key=costs),'ratio':sorted(fixed,key=lambda g:-values(g)/costs(g)),'value':sorted(fixed,key=lambda g:-values(g))}
            for pol,g in fo.items():rows.append({'corpus':corpus,'structure':'fixed','objective':objective,'window':win,'batch_size':k,'policy':pol,'score':group_score(g,p,v,c,bounds),'upper':ub})
            # Rebatch only prospectively; not equivalent to changing live standard ERS groups retrospectively.
            for pol,order in orders.items():rows.append({'corpus':corpus,'structure':'planned','objective':objective,'window':win,'batch_size':k,'policy':pol,'score':group_score(grouped(order,k),p,v,c,bounds),'upper':ub})
            rr=[group_score(grouped(rg.sample(ids,n),k),p,v,c,bounds) for _ in range(16)]
            for pol,score in [('random_mean',statistics.mean(rr)),('random_best',max(rr))]:rows.append({'corpus':corpus,'structure':'planned','objective':objective,'window':win,'batch_size':k,'policy':pol,'score':score,'upper':ub})
        for pol in ['SPT','ratio','value']:
            s=beam_fixed_order(orders[pol],p,v,c,bounds,choices,16)
            rows.append({'corpus':corpus,'structure':'planned_variable','objective':objective,'window':win,'batch_size':0,'policy':'beam_'+pol,'score':s,'upper':ub})
        # independently validate small-instance approximate beam cannot exceed exact DP (all membership choices)
        sample=rg.sample(ids,min(10,n));sp=[p[i] for i in sample];sv=[v[i] for i in sample];sw=sum(sp)+c
        small_bounds=(sw*lo,sw*hi);ch=[1,2,4,8]
        ex=exact_small(sp,sv,c,small_bounds,ch)
        so=sorted(range(len(sample)),key=lambda i:-sv[i]/sp[i])
        be=beam_fixed_order(so,sp,sv,c,small_bounds,ch,16)
        assert be<=ex+1e-8
        small.append({'corpus':corpus,'objective':objective,'window':win,'n':len(sample),'exact':ex,'beam':be,'sample_ids':[manifest[i]['id'] for i in sample]})
    return rows,small
def writecsv(p,rows):
    if not rows:return
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    summary=json.load((R/'corpus_summary.json').open()); rows=table();actual=actual_stats(rows,summary);writecsv(R/'actual_summary.csv',actual)
    beta,fit_info=fit(rows)
    holdout_fit={}
    for corpus in summary:
      a=[r for r in rows if r['corpus']==corpus and r['implementation']=='bc']
      if a:
        predicted=np.array([beta[0]+beta[1]*r['objects']+beta[2]*r['bytes']/1e6 for r in a])
        observed=np.array([r['closure_ms'] for r in a])
        holdout_fit[corpus]={'n':len(a),'median_absolute_relative_error':float(np.median(np.abs(predicted-observed)/np.maximum(observed,1.)))}
    out={'fit':{'beta_ms':[float(x) for x in beta],**fit_info,'per_corpus_error':holdout_fit},'actual_cases':len(actual),'actual_object_executions':sum(x['objects'] for x in actual),'actual_bc_executions':sum(x['objects'] for x in actual if x['implementation']=='bc')}
    allrows=[];small=[]
    for corpus in summary:
        r,s=best_policies(corpus,read_csv(R/f'{corpus}_manifest.csv'),beta);allrows+=r;small+=s
        print('modeled',corpus,len(r),flush=True)
    writecsv(R/'large_model.csv',allrows);json.dump(small,(R/'small_exact.json').open('w'),indent=2)
    # Select static batch+habit using training data only; freeze size/ordering and evaluate two heldouts.
    picks=[];train=[x for x in allrows if x['corpus']=='govdocs-641' and x['structure']=='planned' and x['policy'] not in ('random_best','random_mean')]
    for obj in ('count','bytes'):
      for win in ('early','mid','late'):
        candidates=[x for x in train if x['objective']==obj and x['window']==win]
        best=max(candidates,key=lambda x:x['score'])
        for corp in ('govdocs-638','cpython-3.12.10'):
          a=[x for x in allrows if x['corpus']==corp and x['structure']=='planned' and x['objective']==obj and x['window']==win]
          k=summary[corp]['records'] if best['batch_size']==summary['govdocs-641']['records'] else best['batch_size']
          chosen=next(x for x in a if x['batch_size']==k and x['policy']==best['policy'])
          oracle=max(x['score'] for x in a)
          picks.append({'corpus':corp,'objective':obj,'window':win,'train_batch':best['batch_size'],'policy':best['policy'],'heldout_batch':k,'heldout_score':chosen['score'],'heldout_best_static_retro':oracle})
    out['transfer']=picks;out['large_model_rows']=len(allrows);out['small_exact_cases']=len(small)
    json.dump(out,(R/'summary.json').open('w'),indent=2);print(json.dumps(out,indent=2))
if __name__=='__main__':main()
