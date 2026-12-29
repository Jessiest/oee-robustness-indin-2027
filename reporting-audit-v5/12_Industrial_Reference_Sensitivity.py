"""Private case extension: reference construction, count-unit and APQ sensitivity.

Inputs: processed notebooks 01–03; outputs are industrial aggregates if the
inputs are industrial. Do not release such outputs without authorization.
First arrivals are tested as a deliberately biased reference, not full cycles.
"""
import argparse
from pathlib import Path
from importlib import import_module
import pandas as pd
import numpy as np

audit07=import_module('07_Reporting_Audit')
read,sec,merge,in_ranges=(getattr(audit07,x) for x in ('read','sec','merge','in_ranges'))


def compute(audit, cycles, scenario, aggregates, out):
    out.mkdir(parents=True,exist_ok=True)
    c=read(cycles,'cycle_observations.csv',parse_dates=['Timestamp','Prev'])
    # Pre-evaluation fit retains complete spacings strictly within a segment.
    h=c.loc[c.Planned_Day & c.Timestamp.lt('2026-06-01') & ~c.At_End].copy()
    between=h.query("Kind=='BETWEEN' and not Prev_At_End")
    first=h.query("Kind=='FIRST'")
    pooled=pd.read_csv(aggregates/'pooled_metrics.csv').query("Support=='BASE' and Policy=='Gross'").set_index('Machine_ID')
    rows=[]
    for m,z in pooled.iterrows():
        b=between.loc[between.Machine_ID.eq(m),'Seconds']; f=first.loc[first.Machine_ID.eq(m),'Seconds']
        assert np.isclose(b.median(),z.FIT_P50)
        for label,sample in [('Strict_between',b),('First_only',f),('Pooled_first_and_between',pd.concat([b,f]))]:
            if not len(sample):continue
            p05,p50=sample.quantile(.05),sample.median()
            rows.append(dict(Machine_ID=m,Reference=label,N=len(sample),P05=p05,P50=p50,
                             P50_score_pct=100*p50*z.Good_Equivalent/z.Seconds,Count_ratio=z.cM_s/p50))
    pd.DataFrame(rows).to_csv(out/'first_completion_sensitivity.csv',index=False)
    # M02: reference may be biased by missing rows. Compare raw consecutive
    # recorded rows *inside* the same machining segment, including zero rows.
    # Restrict to history; do not assume zeros are completions.
    p=read(audit,'production_events.csv',parse_dates=['Timestamp'])
    p=p.loc[p.Machine_ID.eq('M02') & p.Timestamp.lt('2026-06-01')].copy()
    raw=read(audit,'intervals_unsplit.csv',parse_dates=['Interval_Start','Interval_End'])
    raw=raw.query("Machine_ID=='M02' and Coverage_Status=='INFERRED_WITHIN_FILE' and Original_State=='MACHINING'")
    adjacency=[]
    for file,z in p.groupby('Month'):
        z=z.sort_values('Timestamp').copy()
        q=raw[raw.Month.eq(file)]; ranges=merge(zip(sec(q.Interval_Start),sec(q.Interval_End)))
        if not ranges:continue
        a,b=np.asarray(ranges).T; t=sec(z.Timestamp)
        j=np.searchsorted(a,t,side='right')-1
        valid=(j>=0)&(t>a[np.maximum(j,0)])&(t<b[np.maximum(j,0)])
        pos=z.Positive_Event.to_numpy();planned=z.Planned_Day.to_numpy();
        ix=np.flatnonzero(valid[1:]&valid[:-1]&(j[1:]==j[:-1])&planned[1:]&planned[:-1]&(np.diff(t)>0))+1
        for i in ix:
            label=('P' if pos[i-1] else 'Z')+('P' if pos[i] else 'Z')
            adjacency.append(dict(Month=file,Pair=label,Seconds=t[i]-t[i-1]))
    adj=pd.DataFrame(adjacency,columns=['Month','Pair','Seconds'])
    rows=[]
    for label,q in [('adjacent_PP',adj.query("Pair=='PP'")),('adjacent_ZZ',adj.query("Pair=='ZZ'")),('all_adjacent',adj)]:
        if len(q):rows.append(dict(Reference=label,N=len(q),P05=q.Seconds.quantile(.05),P50=q.Seconds.median(),Count_ratio=pooled.loc['M02','cM_s']/q.Seconds.median()))
    if len(adj):
        for month,q in adj.query("Pair=='PP'").groupby('Month'):
            rows.append(dict(Reference='adjacent_PP_'+str(month),N=len(q),P05=q.Seconds.quantile(.05),P50=q.Seconds.median(),Count_ratio=pooled.loc['M02','cM_s']/q.Seconds.median()))
    pd.DataFrame(rows).to_csv(out/'M02_historical_cadence_checks.csv',index=False)
    # Cross-check actual A,P,Q from the existing event-consistent scenario grid.
    s=read(scenario,'scenarios.csv').query("Scope=='COMMON' and Period=='ALL' and Standby=='AVAILABILITY'").copy()
    s['Score_event_Q']=s.A*s.P*s.Q_cycle
    s['Score_piece_Q']=s.A*s.P*s.Q_piece
    s['Quality_difference_pp']=100*(s.Q_piece-s.Q_cycle)
    assert np.allclose(s.Score_event_Q,s.OEE)
    assert np.allclose(s.Score_piece_Q,s.OEE_piece)
    s['cM_s']=3600*s.Machining_hours/s.Cycles
    s['Reference_minus_cM_s']=s.Reference_sec-s.cM_s
    s[['Machine_ID','Reference','Reference_sec','Threshold_sec','A','P','Q_cycle','Q_piece','Score_event_Q','Score_piece_Q','Quality_difference_pp','cM_s','Reference_minus_cM_s']].to_csv(out/'APQ_reference_stop_sensitivity.csv',index=False)
    # Descriptive flag sensitivity, not threshold optimization.
    cov=pd.read_csv(aggregates/'coverage.csv').set_index('Machine_ID')
    states=pd.read_csv(aggregates/'weekly_state_counts.csv').query("Support=='BASE'")
    d=[]
    for m,z in pooled.iterrows():
        for threshold in (.50,.60,.70,.80,.90,.95):
            d.append(dict(Machine_ID=m,Check='coverage',Threshold=threshold,Value=cov.loc[m,'INFERRED_WITHIN_FILE']/cov.loc[m,'Nominal_Hours'],Flag=cov.loc[m,'INFERRED_WITHIN_FILE']/cov.loc[m,'Nominal_Hours']<threshold))
        for threshold in (1.10,1.15,1.25,1.35,1.50):
            d.append(dict(Machine_ID=m,Check='count_upper',Threshold=threshold,Value=z.Count_Flag_Ratio,Flag=z.Count_Flag_Ratio>threshold))
        zstates=states[states.Machine_ID.eq(m)]
        off=zstates.loc[~zstates.State.isin(['MACHINING','BLOCKEDBYQC']),'Events'].sum()/z.N
        for threshold in (.01,.05,.10):
            d.append(dict(Machine_ID=m,Check='off_state',Threshold=threshold,Value=off,Flag=off>threshold))
    pd.DataFrame(d).to_csv(out/'industrial_threshold_sensitivity.csv',index=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('audit','cycles','scenario','aggregates','out'):ap.add_argument('--'+arg,type=Path,required=True)
    a=ap.parse_args();compute(a.audit,a.cycles,a.scenario,a.aggregates,a.out)
