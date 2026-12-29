"""Controlled simulations using the same state-event/counter concept as the demo generator.

No corporate input is required. Generate new clean fixtures, inject faults only
after fitting historical cadence, and apply fixed rules from reporting_rules.py.
The oracle is the clean generated log; the independent manifest exists ONLY for
the documented-calendar/unit tests. Illustrative validation, not industrial calibration.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from reporting_rules import coverage_flag, count_flag, state_flag, metadata_flag, rank_flag, gap_flag

SEEDS=range(12000,12040)
TARGET=120  # fictional seconds per two-piece completion; not an industrial value
WEEK=7*86400
ACTIVE=6*86400
CALENDAR='MonSat_24h'
UNIT='event'


def generate(rng, n_weeks, machine, near_tie=False):
    """Timestamped transitions at one-hour blocks, plus a terminal marker per weekly file.
    Production occurs at positive inter-completion spacings inside machining.
    A/B are fictional. Calendar coverage and all reported state labels are known.
    """
    logs=[]; counters=[]; spacings=[]
    for w in range(n_weeks):
        for start in range(0,ACTIVE,3600):
            t=w*WEEK+start
            m=int(rng.integers(2100,2401) if machine=='A' else rng.integers(1560,1861))
            if near_tie:
                # Three weeks favor B slightly; one favors A strongly. A near-tie is deliberately engineered.
                m=int(rng.integers(2100,2401) if machine=='A' else rng.integers(2250,2551) if w<3 else rng.integers(1500,1801))
            if start//3600%24 not in range(6,22): m-=180 # lower night production, known calendar unchanged
            q=60; f=int(rng.integers(180,301))
            logs.extend([(w,t,'MACHINING'),(w,t+m,'BLOCKED'),(w,t+3600-f-q,'FAULTED'),(w,t+3600-q,'BLOCKEDBYQC')])
            prev=None; now=t
            while True:
                now+=int(rng.integers(115,126))
                if now>=t+m:break
                if prev is not None:spacings.append(now-prev)
                prev=now
                # Two pieces per completion, occasional rejection of one piece.
                counters.append((w,now,2,0) if rng.random()>.025 else (w,now,1,1))
        logs.append((w,w*WEEK+ACTIVE,'END'))
    return (pd.DataFrame(logs,columns=['Week','Time','State']),pd.DataFrame(counters,columns=['Week','Time','Good','Bad']),float(np.median(spacings)))


def reconstruct(logs, counters):
    logs=logs.sort_values(['Week','Time']).copy()
    logs['End']=logs.groupby('Week').Time.shift(-1)
    iv=logs.dropna(subset=['End']).copy();iv['End']=iv.End.astype('int64');iv['Seconds']=iv.End-iv.Time
    assert (iv.Seconds>0).all()
    p=counters.sort_values('Time').copy()
    a=iv.Time.to_numpy();b=iv.End.to_numpy();i=np.searchsorted(a,p.Time.to_numpy(),side='right')-1
    valid=(i>=0)&(p.Time.to_numpy()<b[np.maximum(i,0)])
    p=p.loc[valid].copy();p['State']=iv.State.to_numpy()[i[valid]]
    return iv,p


def measure(logs,counters,p50):
    iv,p=reconstruct(logs,counters)
    pos=p[(p.Good+p.Bad)>0].copy()
    g=(pos.Good/(pos.Good+pos.Bad)).sum();t=iv.Seconds.sum();m=iv.loc[iv.State.eq('MACHINING'),'Seconds'].sum()
    off=pos.loc[~pos.State.isin(['MACHINING','BLOCKEDBYQC'])].shape[0]
    return dict(Coverage=coverage_flag(t,4*ACTIVE),Count=count_flag(m,len(pos),p50),State=state_flag(off,len(pos)),
                Observed=t/(4*ACTIVE),Ratio=m/len(pos)/p50,Off_share=off/len(pos),Score=100*TARGET*g/t)


def inject(logs,counters,rng,scenario,level):
    l=logs.copy();p=counters.copy()
    if scenario=='counter_zero' or scenario=='counter_drop':
        # A uniformly random fraction of true positive events is zeroed or deleted; no label passed to the detector.
        ids=rng.choice(p.index,size=round(level*len(p)),replace=False)
        if scenario=='counter_zero':p.loc[ids,['Good','Bad']]=0
        else:p=p.drop(ids)
    elif scenario=='missing_file':
        # One complete weekly file vanishes. The expected partition manifest is unchanged.
        wk=int(rng.integers(0,4));l=l.loc[l.Week.ne(wk)];p=p.loc[p.Week.ne(wk)]
    elif scenario in ['machining_relabel','wait_relabel']:
        source='MACHINING' if scenario=='machining_relabel' else 'BLOCKED'
        ids=l.index[l.State.eq(source)];ids=rng.choice(ids,size=round(level*len(ids)),replace=False)
        l.loc[ids,'State']='FAULTED'
    elif scenario=='lost_transitions':
        # One 3h continuous interval is incorrectly inferred after deleting internal transitions.
        w=int(rng.integers(0,4));start=w*WEEK+int(rng.integers(0,141))*3600
        l=l.loc[~((l.Time>start)&(l.Time<start+3*3600))]
    elif scenario=='true_slowdown':
        # A real cadence change with complete acquisition, not a count failure.
        # Thin by time within each machining segment rather than deleting records of actual cycles.
        l=l.copy();iv,joined=reconstruct(l,p);joined=joined.copy()
        a=iv.Time.to_numpy();idx=np.searchsorted(a,joined.Time.to_numpy(),side='right')-1
        joined['Segment']=idx
        kept=joined.groupby('Segment').cumcount()%2==0
        p=joined.loc[kept,['Week','Time','Good','Bad']]
    elif scenario=='true_long_stop':
        # A genuine 3h non-producing stop, represented faithfully by the logger.
        length=int(level) if level>1 else 3
        w=int(rng.integers(0,4));start=w*WEEK+int(rng.integers(0,144-length+1))*3600
        l=l.loc[~((l.Time>start)&(l.Time<start+length*3600))].copy()
        l.loc[l.Time.eq(start),'State']='FAULTED';p=p.loc[~((p.Time>=start)&(p.Time<start+length*3600))]
    return l,p


def weekly_scores(logs,counters):
    iv,p=reconstruct(logs,counters);p=p[(p.Good+p.Bad)>0].copy();p['G']=p.Good/(p.Good+p.Bad)
    return iv.groupby('Week').Seconds.sum().to_numpy(),p.groupby('Week').G.sum().to_numpy()


def rank_diffs(a,b):
    ta,ga=weekly_scores(*a);tb,gb=weekly_scores(*b)
    def diff(t1,g1,t2,g2):return 100*TARGET*(g1.sum()/t1.sum()-g2.sum()/t2.sum())
    vals=[diff(ta,ga,tb,gb)]
    for k in range(4):
        keep=np.arange(4)!=k;vals.append(diff(ta[keep],ga[keep],tb[keep],gb[keep]))
    # Apply the identical, matched interval-union logic used for industrial gap scenarios.
    from importlib import import_module
    helpers=import_module('07_Reporting_Audit')
    iv_a,p_a=reconstruct(*a);iv_b,p_b=reconstruct(*b)
    support=[(w*WEEK,w*WEEK+ACTIVE) for w in range(4)]
    for hours in (1,4,12):
        long=pd.concat([iv_a,iv_b]).query('Seconds > @hours*3600')
        retained=helpers.subtract(support,zip(long.Time,long.End));t=sum(y-x for x,y in retained)
        def good(p):
            z=p.loc[helpers.in_ranges(retained,p.Time.to_numpy())];z=z[z.Good+z.Bad>0]
            return (z.Good/(z.Good+z.Bad)).sum()
        vals.append(100*TARGET*(good(p_a)-good(p_b))/t)
    # Calendar sensitivity on identical support and identically filtered events.
    # Fixture time zero is Monday; each weekly log spans Monday–Saturday.
    for days,hours in ((5,range(24)),(6,range(6,22)),(5,range(6,22))):
        def good_clock(p):
            z=p.loc[((p.Time//86400)%7 < days)&((p.Time//3600)%24).isin(hours)&((p.Good+p.Bad)>0)]
            return (z.Good/(z.Good+z.Bad)).sum()
        t=4*days*len(hours)*3600
        vals.append(100*TARGET*(good_clock(p_a)-good_clock(p_b))/t)
    return vals


def run(out):
    out.mkdir(parents=True,exist_ok=True);rows=[];ranks=[]
    configs=[('clean',0),('counter_zero',.10),('counter_zero',.25),('counter_zero',.50),('counter_drop',.10),('counter_drop',.25),('counter_drop',.50),('missing_file',.25),('machining_relabel',.02),('machining_relabel',.10),('wait_relabel',.25),('lost_transitions',1),('true_slowdown',.50),('true_long_stop',1)]
    for seed in SEEDS:
        rng=np.random.default_rng(seed)
        _,_,p50=generate(rng,2,'A') # separate clean history, never refitted after injecting faults
        l,p,_=generate(rng,4,'A'); clean=measure(l,p,p50)
        for scen,lv in configs:
            ll,pp=inject(l,p,rng,scen,lv); r=measure(ll,pp,p50)
            iv,_=reconstruct(ll,pp)
            # Gap flag is an investigation trigger, not proof of missing transitions.
            r['Gap']=gap_flag(iv.Seconds.max())
            r['Calendar']=metadata_flag(CALENDAR,CALENDAR);r['Unit']=metadata_flag(UNIT,UNIT)
            # Genuine operating changes are not measurement errors.
            error=np.nan if scen.startswith('true_') else r['Score']-clean['Score']
            rows.append(dict(Seed=seed,Scenario=scen,Level=lv,Score_error_pp=error,**r))
        # Test supplied wrong metadata; also test the absence of an independent source.
        for scen,configured,documented,key in [('calendar_wrong','MonSat_06_22',CALENDAR,'Calendar'),('calendar_unverified','MonSat_06_22',None,'Calendar'),('unit_wrong','piece',UNIT,'Unit'),('unit_unverified','piece',None,'Unit')]:
            r=dict(clean,Gap='pass',Calendar='pass',Unit='pass');r[key]=metadata_flag(configured,documented)
            if key=='Unit':
                iv,pos=reconstruct(l,p);r['Score']=100*TARGET*pos.Good.sum()/iv.Seconds.sum()
            else:
                # 06:00–22:00 correct matching of numerator and denominator to the wrong calendar.
                z=p[(p.Time//3600%24>=6)&(p.Time//3600%24<22)]
                r['Score']=100*TARGET*(z.Good/(z.Good+z.Bad)).sum()/(4*6*16*3600)
            rows.append(dict(Seed=seed,Scenario=scen,Level=1,Score_error_pp=r['Score']-clean['Score'],**r))
        for scenario,near in [('separated',False),('regime_shift',True)]:
            aa=generate(rng,4,'A',near)[:2];bb=generate(rng,4,'B',near)[:2]
            aa=inject(*aa,rng,'true_long_stop',5);bb=inject(*bb,rng,'true_long_stop',3)
            diffs=rank_diffs(aa,bb)
            ranks.append(dict(Seed=seed,Scenario=scenario,Min_diff_pp=min(diffs),Max_diff_pp=max(diffs),Baseline_diff_pp=diffs[0],Rank=rank_flag(diffs),Sign_flip=min(diffs)<0<max(diffs)))
    results=pd.DataFrame(rows);results.to_csv(out/'fault_trials.csv',index=False)
    summary=[]
    for (scenario,level),g in results.groupby(['Scenario','Level'],sort=False):
        x=dict(Scenario=scenario,Level=level,Trials=len(g))
        for rule in ['Coverage','Count','State','Gap','Calendar','Unit']:
            x[rule+'_flag']=int(g[rule].eq('flag').sum());x[rule+'_unknown']=int(g[rule].eq('unknown').sum())
        x['Median_score_error_pp']=g.Score_error_pp.median() if g.Score_error_pp.notna().any() else np.nan
        summary.append(x)
    pd.DataFrame(summary).to_csv(out/'fault_summary.csv',index=False)
    rank=pd.DataFrame(ranks);rank.to_csv(out/'rank_trials.csv',index=False)
    rank_summary=rank.groupby('Scenario').agg(Trials=('Rank','size'),Held=('Rank',lambda x:x.eq('flag').sum()),Sign_flips=('Sign_flip','sum')).reset_index();rank_summary.to_csv(out/'rank_summary.csv',index=False)
    # Descriptive threshold sensitivity on the same fixtures, not a threshold search.
    sensitivity=[]
    for (scenario,level),g in results.groupby(['Scenario','Level']):
        for upper in (1.15,1.25,1.50):
            sensitivity.append(dict(Scenario=scenario,Level=level,Rule='Count_ratio_upper',Threshold=upper,Flagged=int((g.Ratio>upper).sum()),Trials=len(g)))
        for limit in (.01,.05,.10):
            sensitivity.append(dict(Scenario=scenario,Level=level,Rule='Off_state_fraction',Threshold=limit,Flagged=int((g.Off_share>limit).sum()),Trials=len(g)))
        for limit in (.80,.90,.95):
            sensitivity.append(dict(Scenario=scenario,Level=level,Rule='Coverage_min',Threshold=limit,Flagged=int((g.Observed<limit).sum()),Trials=len(g)))
    for scenario,g in rank.groupby('Scenario'):
        for margin in (0,2,5):
            passed=((g.Min_diff_pp>0)&(g.Min_diff_pp>=margin))|((g.Max_diff_pp<0)&(g.Max_diff_pp<=-margin))
            sensitivity.append(dict(Scenario=scenario,Level=0,Rule='Rank_margin_pp',Threshold=margin,Flagged=int((~passed).sum()),Trials=len(g)))
    pd.DataFrame(sensitivity).to_csv(out/'threshold_sensitivity.csv',index=False)
    print(pd.DataFrame(summary).to_string(index=False));print(rank_summary.to_string(index=False))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,default=Path(__file__).resolve().parents[1]/'04_Results'/'09_Fault_Injection')
    run(ap.parse_args().out)
