"""Private-data extension: calendar, long-interval and weekly diagnostic checks.

Run with the processed notebook 01 and 03 outputs, and 07 aggregate folder.
Only aggregate output files are written; never publish industrial outputs without permission.
"""
import argparse
import importlib
from pathlib import Path
import numpy as np
import pandas as pd
from reporting_rules import coverage_flag, count_flag, state_flag, metadata_flag, rank_flag, gap_flag

audit07 = importlib.import_module('07_Reporting_Audit')
read, sec, merge, subtract, time_in, in_ranges = (getattr(audit07, k) for k in ('read','sec','merge','subtract','time_in','in_ranges'))


def periodic_prefix(x, hours):
    """Scheduled seconds before x on a repeating 7-day schedule; Unix epoch Thursday."""
    mask = np.array([int((h//24+3)%7 in hours[0] and h%24 in hours[1]) for h in range(168)])
    prefix = np.r_[0,np.cumsum(mask)]*3600
    weeks, rest = np.divmod(x, 604800)
    idx, rem = np.divmod(rest, 3600)
    return weeks*prefix[-1]+prefix[idx]+mask[idx]*rem


def scheduled_overlap(a,b,days,hours):
    return periodic_prefix(b,(days,hours))-periodic_prefix(a,(days,hours))


def compute(audit, scenario, aggregates, out):
    out.mkdir(parents=True, exist_ok=True)
    raw=read(audit,'intervals_unsplit.csv',parse_dates=['Interval_Start','Interval_End'])
    raw=raw.query("Coverage_Status=='INFERRED_WITHIN_FILE'").copy()
    raw['a'],raw['b']=sec(raw.Interval_Start),sec(raw.Interval_End)
    raw['actual_seconds']=raw.b-raw.a
    assert (raw.actual_seconds>0).all()
    w=read(scenario,'common_windows.csv',parse_dates=['Start','End'])
    ranges=merge(zip(sec(w.Start),sec(w.End))); T=sum(b-a for a,b in ranges)
    raw['common_seconds']=time_in(ranges,raw.a.to_numpy(),raw.b.to_numpy())
    raw['nominal_seconds']=scheduled_overlap(raw.a.to_numpy(),raw.b.to_numpy(),range(6),range(24))
    # Exclude original intervals before clipping, not fragments created by the calendar.
    state_rows=[]; gaps=[]; hourly=[]; weekdays=[]
    for m,g in raw.groupby('Machine_ID'):
        assert g.common_seconds.sum()==T
        for threshold in [1,4,12]:
            long=g[g.Original_Interval_sec.gt(threshold*3600)]
            for st,h in long.groupby('Original_State'):
                state_rows.append(dict(Machine_ID=m,Threshold_h=threshold,State=st,Common_hours=h.common_seconds.sum()/3600,Nominal_hours=h.nominal_seconds.sum()/3600))
            retained=subtract(ranges,zip(long.a,long.b))
            gaps.append(dict(Machine_ID=m,Threshold_h=threshold,Removed_hours=(T-sum(b-a for a,b in retained))/3600,Removed_pct=100*(T-sum(b-a for a,b in retained))/T))
        a=g.a.to_numpy(); b=g.b.to_numpy(); long=g.Original_Interval_sec.gt(3600).to_numpy()
        # All-month coverage by clock hour/weekday. Rates use recorded seconds, not the number of interval starts.
        for h in range(24):
            s=scheduled_overlap(a,b,range(6),[h]);
            hourly.append(dict(Machine_ID=m,Hour=h,Observed_hours=s.sum()/3600,Long_hours=s[long].sum()/3600,Machining_hours=s[g.Original_State.eq('MACHINING')].sum()/3600,Long_share_pct=100*s[long].sum()/s.sum()))
        for d in range(7):
            s=scheduled_overlap(a,b,[d],range(24))
            weekdays.append(dict(Machine_ID=m,Day=d,Observed_hours=s.sum()/3600,Long_hours=s[long].sum()/3600,Machining_hours=s[g.Original_State.eq('MACHINING')].sum()/3600,Long_share_pct=100*s[long].sum()/s.sum()))
    pd.DataFrame(state_rows).to_csv(out/'long_by_state.csv',index=False)
    pd.DataFrame(gaps).to_csv(out/'long_common_by_machine.csv',index=False)
    pd.DataFrame(hourly).to_csv(out/'long_by_hour.csv',index=False)
    pd.DataFrame(weekdays).to_csv(out/'long_by_weekday.csv',index=False)
    # Compare clock/calendar assumptions on the ORIGINAL common time; counts filtered identically.
    p=read(audit,'production_events.csv',parse_dates=['Timestamp']).query("Coverage_Status=='INFERRED_WITHIN_FILE' and Positive_Event").copy()
    p['ts']=sec(p.Timestamp);p=p.loc[in_ranges(ranges,p.ts.to_numpy())].copy()
    p['ge']=p.Good_Pieces/(p.Good_Pieces+p.Bad_Pieces)
    a,b=np.asarray(ranges).T
    clock=[]
    rules=[('MonSat_24h',range(6),range(24)),('MonFri_24h',range(5),range(24)),('MonSat_06_22',range(6),range(6,22)),('MonFri_06_22',range(5),range(6,22))]
    for label,days,hours in rules:
        t=scheduled_overlap(a,b,days,hours).sum()
        for m,g in p.groupby('Machine_ID'):
            z=g[g.Timestamp.dt.dayofweek.isin(days)&g.Timestamp.dt.hour.isin(hours)]
            clock.append(dict(Calendar=label,Machine_ID=m,Hours=t/3600,Removed_hours=(T-t)/3600,Target_pct=100*154*z['ge'].sum()/t,Good_pieces_h=3600*z.Good_Pieces.sum()/t,Events=len(z)))
    pd.DataFrame(clock).to_csv(out/'calendar_sensitivity.csv',index=False)
    # Use counts that were already matched to precisely the same reconstructed clock window.
    c=pd.read_csv(aggregates/'weekly_state_counts.csv').query("Support=='BASE'")
    weekly=[]
    for (m,wk),g in c.groupby(['Machine_ID','Week']):
        t=g.Seconds.sum(); wait=g.State.isin(['BLOCKED','STARVED']); fault=g.State.eq('FAULTED'); machining=g.State.eq('MACHINING')
        if t==0: continue  # no common observation in this week; do not report a zero score
        z=g[~wait]; net=z.Seconds.sum(); ge=g.Good_Equivalent.sum()
        weekly.append(dict(Machine_ID=m,Week=wk,Hours=t/3600,Target_pct=100*154*ge/t,Net_wait_pct=100*154*z.Good_Equivalent.sum()/net if net else np.nan,Good_pieces_h=3600*g.Good_Pieces.sum()/t,Wait_pct=100*g.loc[wait,'Seconds'].sum()/t,Fault_pct=100*g.loc[fault,'Seconds'].sum()/t,Machining_pct=100*g.loc[machining,'Seconds'].sum()/t,Net_wait_hours=net/3600))
    pd.DataFrame(weekly).to_csv(out/'weekly_diagnostics.csv',index=False)
    # Apply the same illustrative gates used in the controlled simulation.
    cov=pd.read_csv(aggregates/'coverage.csv').set_index('Machine_ID')
    pooled=pd.read_csv(aggregates/'pooled_metrics.csv')
    gr=pooled.query("Support=='BASE' and Policy=='Gross'").set_index('Machine_ID')
    rows=[]
    for m,g in c.groupby('Machine_ID'):
        z=gr.loc[m];off=g.loc[~g.State.isin(['MACHINING','BLOCKEDBYQC']),'Events'].sum()
        mx=raw.loc[raw.Machine_ID.eq(m)&raw.common_seconds.gt(0),'Original_Interval_sec'].max()
        rows.append(dict(Machine_ID=m,Coverage=coverage_flag(cov.loc[m,'INFERRED_WITHIN_FILE'],cov.loc[m,'Nominal_Hours']),Count=count_flag(z.M_sec,z.N,z.FIT_P50),State=state_flag(off,z.N),Off_state_pct=100*off/z.N,Gap=gap_flag(mx),Calendar=metadata_flag('MonSat_24h',None),Unit=metadata_flag('event',None)))
    pd.DataFrame(rows).to_csv(out/'industrial_rules.csv',index=False)
    # Matched gross time, all available week omissions, all gap variants and alternative calendars.
    weekly_df=pd.DataFrame(weekly)
    wmetric=pd.read_csv(aggregates/'weekly_metrics.csv').query("Support=='BASE' and Policy=='Gross' and Seconds>0")
    gapmetric=pooled.query("Policy=='Gross'")
    cal=pd.DataFrame(clock); ranks=[]; scenario_rows=[]
    import itertools
    for m,n in itertools.combinations(['M01','M03','M04'],2):
        diffs=[]
        for s,g in gapmetric.groupby('Support'):
            v=g.set_index('Machine_ID').Target_pct; diffs.append((str(s),v[m]-v[n]))
        for w in sorted(wmetric.Week.unique()):
            rest=wmetric[wmetric.Week!=w].groupby('Machine_ID')[['Seconds','Good_Equivalent']].sum()
            v=100*154*rest.Good_Equivalent/rest.Seconds;diffs.append((f'omit_{w}',v[m]-v[n]))
        for s,g in cal.groupby('Calendar'):
            v=g.set_index('Machine_ID').Target_pct;diffs.append((s,v[m]-v[n]))
        for label,value in diffs:scenario_rows.append(dict(A=m,B=n,Scenario=label,Diff_pp=value))
        vals=[x[1] for x in diffs];ranks.append(dict(A=m,B=n,Min_pp=min(vals),Max_pp=max(vals),Decision=rank_flag(vals)))
    pd.DataFrame(ranks).to_csv(out/'industrial_rank_rules.csv',index=False)
    pd.DataFrame(scenario_rows).to_csv(out/'industrial_rank_scenarios.csv',index=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--audit',type=Path,required=True);ap.add_argument('--scenario',type=Path,required=True)
    ap.add_argument('--aggregates',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args();compute(args.audit,args.scenario,args.aggregates,args.out)
