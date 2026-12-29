"""Reproduce the reporting audit from processed notebooks 01, 02 and 03.

Run from the project root (or pass paths to the three result archives/directories).
Only anonymized aggregates are written. No raw event timestamps are exported.
Outputs are for private review; obtain industrial authorization before publishing.
"""
import argparse
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import pandas as pd


def read(path, name, **kwargs):
    p = Path(path)
    if p.is_dir():
        return pd.read_csv(p / name, **kwargs)
    with ZipFile(p) as z:
        names = [n for n in z.namelist() if Path(n).name == name]
        if len(names) != 1:
            raise ValueError(f"{name}: ambiguous/missing in {p}")
        return pd.read_csv(z.open(names[0]), **kwargs)


def sec(s):
    return pd.to_datetime(s).to_numpy(dtype="datetime64[s]").astype("int64")


def merge(ranges):
    result = []
    for a, b in sorted(ranges):
        if a >= b:
            continue
        if result and a <= result[-1][1]:
            result[-1] = (result[-1][0], max(result[-1][1], b))
        else:
            result.append((a, b))
    return result


def subtract(ranges, exclusions):
    """Difference of half-open interval unions, all at integer second precision."""
    out = []
    exclusions = merge(exclusions)
    j = 0
    for a, b in ranges:
        while j < len(exclusions) and exclusions[j][1] <= a:
            j += 1
        at = a
        k = j
        while k < len(exclusions) and exclusions[k][0] < b:
            x, y = exclusions[k]
            if at < x:
                out.append((at, min(x, b)))
            at = max(at, y)
            if at >= b:
                break
            k += 1
        if at < b:
            out.append((at, b))
    return out


def time_in(ranges, starts, ends):
    if not ranges:
        return np.zeros(len(starts), dtype=np.int64)
    a, b = np.asarray(ranges, dtype=np.int64).T
    total = np.r_[0, np.cumsum(b - a)]
    def cumulative(x):
        idx = np.searchsorted(b, x, side="right")
        k = np.minimum(idx, len(a)-1)
        return total[idx] + np.where(idx < len(a), np.clip(x-a[k], 0, b[k]-a[k]), 0)
    return cumulative(ends) - cumulative(starts)


def in_ranges(ranges, stamps):
    if not ranges:
        return np.zeros(len(stamps), dtype=bool)
    a, b = np.asarray(ranges, dtype=np.int64).T
    i = np.searchsorted(a, stamps, side="right") - 1
    return (i >= 0) & (stamps < b[np.maximum(i, 0)])


def resolve(name, roots, folders):
    for base in roots:
        for folder in (*folders, name):
            p = base / folder
            if p.exists():
                return p
    raise FileNotFoundError(name)


def compute(audit, cycles, scenario, out):
    out.mkdir(parents=True, exist_ok=True)
    d = read(audit, "intervals_daily.csv", parse_dates=["Interval_Start","Interval_End"])
    p = read(audit, "production_events.csv", parse_dates=["Timestamp"])
    w = read(scenario, "common_windows.csv", parse_dates=["Start","End"])
    refs = read(scenario, "reference_candidates.csv")
    s = read(scenario, "scenarios.csv")
    base = s.query("Scope=='COMMON' and Period=='ALL' and Threshold_sec==120 and Standby=='AVAILABILITY' and Reference=='TARGET'").set_index("Machine_ID")
    state_detail = read(scenario, "state_loss_detail.csv")
    raw = read(audit, "intervals_unsplit.csv", parse_dates=["Interval_Start","Interval_End"])
    cyc = read(cycles, "cycle_observations.csv", parse_dates=["Timestamp"])
    unassigned = read(cycles, "unassigned_positive_events.csv")
    unassigned_reasons = unassigned.groupby(["Coverage_Status","Original_State"],dropna=False).size().rename("Events").reset_index()
    print("Unassigned categories:\n", unassigned_reasons.to_string(index=False))
    unassigned_reasons.to_csv(out/"unassigned_reasons.csv",index=False)
    retention=read(cycles,"cycle_retention.csv")
    production=read(audit,"production_summary.csv")
    inventory=production.merge(retention,on=["Machine_ID","Positive_Events"],validate="one_to_one")
    files=read(audit,"file_inventory.csv")
    file_counts=files.assign(File_Pair=files.State_File.notna()&files.Production_File.notna()).groupby("Machine_ID").agg(File_Pairs=("File_Pair","sum"),State_Rows=("State_Rows","sum"),Conflicting_Timestamps=("Conflicting_Timestamps","sum"))
    inventory.merge(file_counts,left_on="Machine_ID",right_index=True,validate="one_to_one").to_csv(out/"inventory.csv",index=False)
    positive = p.loc[p.Positive_Event].copy()
    piece_total = int((positive.Good_Pieces + positive.Bad_Pieces).sum())
    print("Positive events / pieces:", len(positive), piece_total)
    fit = cyc.query("Kind=='BETWEEN' and not At_End and not Prev_At_End and Planned_Day").loc[lambda x: x.Timestamp.lt('2026-06-01')].copy()
    fit["Week"] = fit.Timestamp.dt.to_period("W-SUN").dt.start_time
    fit["Week"] = 1 + (fit.Week - fit.Week.min()).dt.days//7
    hist = fit.groupby(["Machine_ID","Week","Seconds"]).size().rename("Count").reset_index()
    hist.to_csv(out/"historical_spacing_histogram.csv", index=False)
    for m,g in fit.groupby("Machine_ID"):
        rr=refs[refs.Machine_ID.eq(m)].set_index("Reference").Seconds
        assert np.isclose(g.Seconds.quantile(.05),rr.FIT_P05)
        assert np.isclose(g.Seconds.median(),rr.FIT_P50)
    ranges=merge(zip(sec(w.Start),sec(w.End)))
    support=sum(b-a for a,b in ranges)
    assert support==w.Seconds.sum()
    mids=sorted(base.index)
    state_names=sorted(d.loc[d.Coverage_Status.eq("INFERRED_WITHIN_FILE"),"Original_State"].unique())
    k=d.loc[d.Planned_Day & d.Coverage_Status.eq("INFERRED_WITHIN_FILE")].copy()
    k["a"],k["b"]=sec(k.Interval_Start),sec(k.Interval_End)
    k=k.loc[(k.a<ranges[-1][1]) & (k.b>ranges[0][0])].copy()
    p=p.loc[p.Planned_Day & p.Coverage_Status.eq("INFERRED_WITHIN_FILE")].copy()
    p["ts"]=sec(p.Timestamp)
    p=p.loc[(p.ts>=ranges[0][0])&(p.ts<ranges[-1][1])].copy()
    p["ge"]=np.where(p.Positive_Event,p.Good_Pieces/(p.Good_Pieces+p.Bad_Pieces),0)
    t0=pd.Timestamp(w.Start.min()).to_period("W-SUN").start_time
    n_weeks=int(np.ceil((ranges[-1][1]-int(sec(pd.Series([t0]))[0]))/(7*86400)))
    bounds=[int(v) for v in sec(pd.date_range(t0,periods=n_weeks+1,freq="7D"))]
    assert ranges[-1][1]<=bounds[-1]
    details=[]
    # All seven states, including QC, are initially in the nominal schedule.
    # Long-gap variants remove an entire original interval on any machine from ALL machines.
    specs={"BASE":ranges}
    long_base=raw.loc[raw.Coverage_Status.eq("INFERRED_WITHIN_FILE")].copy()
    long_base["a"],long_base["b"]=sec(long_base.Interval_Start),sec(long_base.Interval_End)
    for hours in [1,4,12]:
        long=long_base.loc[long_base.Original_Interval_sec.gt(hours*3600)]
        specs[f"GAPS_GT_{hours}H"]=subtract(ranges,zip(long.a,long.b))
    for measure, rr in specs.items():
        for week,(a,b) in enumerate(zip(bounds,bounds[1:]),1):
            wr=[(max(x,a),min(y,b)) for x,y in rr if x<b and y>a]
            for m in mids:
                h=k.loc[k.Machine_ID.eq(m)].copy()
                h["seconds"]=time_in(wr,h.a.to_numpy(),h.b.to_numpy())
                g=p.loc[p.Machine_ID.eq(m)].copy()
                g=g.loc[in_ranges(wr,g.ts.to_numpy())]
                for state in state_names:
                    gs=g.loc[g.Original_State.eq(state)]; hs=h.loc[h.Original_State.eq(state)]
                    details.append(dict(Support=measure,Week=week,Machine_ID=m,State=state,
                        Seconds=int(hs.seconds.sum()),Events=int(gs.Positive_Event.sum()),
                        Good_Equivalent=float(gs["ge"].sum()),Good_Pieces=int(gs.Good_Pieces.sum()),
                        Bad_Pieces=int(gs.Bad_Pieces.sum()),Zero_Rows=int((~gs.Positive_Event).sum())))
                assert h.seconds.sum()==sum(y-x for x,y in wr)
                assert set(g.Original_State).issubset(state_names)
    detail=pd.DataFrame(details)
    detail.to_csv(out/"weekly_state_counts.csv",index=False)
    # Include a second definition of observation time: remove QC or boundary waits,
    # either keeping all event timestamps or removing events in the excluded states.
    policies={"Gross":set(),"Net_QC":{"BLOCKEDBYQC"},"Net_Wait":{"BLOCKED","STARVED"},
              "Net_QC_Wait":{"BLOCKEDBYQC","BLOCKED","STARVED"},"Net_STANDBY":{"STANDBY"}}
    rows=[]
    for (sp,week,m),g in detail.groupby(["Support","Week","Machine_ID"]):
        for policy, excluded in policies.items():
            if sp!="BASE" and policy!="Gross":
                continue
            chosen=g.loc[~g.State.isin(excluded)]
            for counts in ["All","Matched"]:
                if policy=="Gross" and counts=="Matched": continue
                events=g if counts=="All" else chosen
                rows.append(dict(Support=sp,Week=week,Machine_ID=m,Policy=policy,Count_Rule=counts,
                    Seconds=chosen.Seconds.sum(),M_sec=chosen.loc[chosen.State.eq("MACHINING"),"Seconds"].sum(),
                    Wait_sec=chosen.loc[chosen.State.isin(["BLOCKED","STARVED"]),"Seconds"].sum(),
                    Fault_sec=chosen.loc[chosen.State.eq("FAULTED"),"Seconds"].sum(),
                    QC_sec=chosen.loc[chosen.State.eq("BLOCKEDBYQC"),"Seconds"].sum(),
                    Standby_sec=chosen.loc[chosen.State.eq("STANDBY"),"Seconds"].sum(),
                    N=events.Events.sum(),Good_Equivalent=events.Good_Equivalent.sum(),
                    Good_Pieces=events.Good_Pieces.sum(),Bad_Pieces=events.Bad_Pieces.sum(),
                    Zero_Rows=events.Zero_Rows.sum()))
    weekly=pd.DataFrame(rows)
    r=refs.pivot(index="Machine_ID",columns="Reference",values="Seconds")
    def measures(df):
        df=df.merge(r[["FIT_P05","FIT_P50"]],left_on="Machine_ID",right_index=True,validate="many_to_one")
        df["Target_pct"]=100*154*df.Good_Equivalent/df.Seconds
        df["P5_pct"]=100*df.FIT_P05*df.Good_Equivalent/df.Seconds
        df["P50_pct"]=100*df.FIT_P50*df.Good_Equivalent/df.Seconds
        df["cM_s"]=df.M_sec/df.N
        df["Count_Flag_Ratio"]=df.cM_s/df.FIT_P50
        df["Target_per_piece_pct"]=100*154*df.Good_Pieces/df.Seconds
        df["Nonmachining_pct"]=100*(1-df.M_sec/df.Seconds)
        df["Wait_pct"]=100*df.Wait_sec/df.Seconds
        df["Fault_pct"]=100*df.Fault_sec/df.Seconds
        df["QC_pct"]=100*df.QC_sec/df.Seconds
        df["Standby_pct"]=100*df.Standby_sec/df.Seconds
        df["Target_if_all_zeros_good_pct"]=100*154*(df.Good_Equivalent+df.Zero_Rows)/df.Seconds
        df["cM_if_all_zeros_counted_s"]=df.M_sec/(df.N+df.Zero_Rows)
        return df
    totals=weekly.groupby(["Support","Machine_ID","Policy","Count_Rule"],as_index=False)[list(weekly.columns[5:])].sum()
    weekly=measures(weekly)
    totals=measures(totals)
    weekly.to_csv(out/"weekly_metrics.csv",index=False)
    totals.to_csv(out/"pooled_metrics.csv",index=False)
    gross=totals.query("Support=='BASE' and Policy=='Gross'").set_index("Machine_ID")
    assert np.allclose(gross.Target_pct,base.OEE*100)
    assert np.allclose(gross.N,base.Cycles)
    assert np.allclose(gross.M_sec,base.Machining_hours*3600)
    # Verify both 154s and historical reference scores, and raw state times.
    for m,row in gross.iterrows():
        anchor=s.query("Scope=='COMMON' and Period=='ALL' and Threshold_sec==120 and Standby=='AVAILABILITY' and Machine_ID==@m").set_index("Reference")
        assert np.isclose(row.P5_pct,100*anchor.loc["FIT_P05","OEE"])
        assert np.isclose(row.P50_pct,100*anchor.loc["FIT_P50","OEE"])
        check=state_detail.query("Scope=='COMMON' and Period=='ALL' and Threshold_sec==120 and Standby=='AVAILABILITY' and Machine_ID==@m").set_index("Original_State").Total_hours
        dd=detail.query("Support=='BASE' and Machine_ID==@m").groupby("State").Seconds.sum()/3600
        assert np.allclose(dd.reindex(check.index),check)
    # Weekly leave-one-out: use the same removed week for every machine.
    baseweek=weekly.query("Support=='BASE' and Policy=='Gross' and Seconds>0")
    sums=baseweek.groupby("Machine_ID")[["Seconds","Good_Equivalent"]].sum()
    loo=[]
    for week,g in baseweek.groupby("Week"):
        rest=sums-g.set_index("Machine_ID")[["Seconds","Good_Equivalent"]]
        for label, scale in [("TARGET",154),("FIT_P05",r.FIT_P05),("FIT_P50",r.FIT_P50)]:
            v=100*scale*rest.Good_Equivalent/rest.Seconds
            loo.append(dict(Omitted_Week=week,Reference=label,**v.to_dict(),M03_minus_M04=v.M03-v.M04))
    loo=pd.DataFrame(loo)
    loo.to_csv(out/"leave_one_week_out.csv",index=False)
    # M02: test counting only zero rows tagged MACHINING separately from counting all.
    z=int(detail.query("Support=='BASE' and Machine_ID=='M02' and State=='MACHINING'").Zero_Rows.sum())
    m2=gross.loc["M02"]
    m2rows=[]
    for label, n_zero in [("Machining_zeros",z),("All_zeros",int(m2.Zero_Rows))]:
        for f in [0,.25,.5,.75,1]:
            n=m2.N+f*n_zero
            for yield_assumed in [0,.5,1]:
                m2rows.append(dict(Zero_Scope=label,Fraction_assumed_cycles=f,Assumed_yield=yield_assumed,
                    New_N=n,cM_sec=m2.M_sec/n,Count_Flag_Ratio=m2.M_sec/n/m2.FIT_P50,
                    Target_pct=100*154*(m2.Good_Equivalent+f*n_zero*yield_assumed)/m2.Seconds))
    pd.DataFrame(m2rows).to_csv(out/"M02_hypotheses.csv",index=False)
    print("\nPooled gross:")
    print(gross[["Seconds","N","Good_Pieces","Bad_Pieces","Target_pct","P5_pct","P50_pct","cM_s","Count_Flag_Ratio","Target_per_piece_pct","Wait_pct","Fault_pct","QC_pct","Standby_pct","Zero_Rows","Target_if_all_zeros_good_pct","cM_if_all_zeros_counted_s"]].round(3).to_string())
    print("\nAccounting & long-gap sensitivity:")
    print(totals[["Support","Machine_ID","Policy","Count_Rule","Seconds","N","Target_pct","Nonmachining_pct","Wait_pct","Fault_pct"]].round(3).to_string(index=False))
    print("\nWeekly target scores:")
    print(baseweek.pivot(index="Week",columns="Machine_ID",values="Target_pct").round(3).to_string())
    print("\nLeave one week out:")
    print(loo.round(3).to_string(index=False))
    # Common-support interval length audit; same thresholds applied to the full 6-month nominal schedule.
    a=d.loc[d.Planned_Day & d.Coverage_Status.eq("INFERRED_WITHIN_FILE")].copy()
    long=[]
    for m,g in a.groupby("Machine_ID"):
        for hours in [1,4,12,24]:
            q=g.loc[g.Original_Interval_sec.gt(hours*3600)]
            long.append(dict(Machine_ID=m,Threshold_h=hours,Flagged_hours=q.Duration_sec.sum()/3600,
                             Nominal_recorded_hours=g.Duration_sec.sum()/3600,
                             Flagged_share_pct=100*q.Duration_sec.sum()/g.Duration_sec.sum()))
    pd.DataFrame(long).to_csv(out/"long_interval_audit.csv",index=False)
    print("\nLong original intervals, all months:")
    print(pd.DataFrame(long).round(3).to_string(index=False))
    # Raw coverage and fit references already anonymized (no source paths).
    read(audit,"coverage_machine_hours.csv").to_csv(out/"coverage.csv",index=False)
    refs.to_csv(out/"references.csv",index=False)
    # Explicit baseline threshold effect for M04 (original loss allocation).
    s.query("Scope=='COMMON' and Period=='ALL' and Machine_ID=='M04' and Standby=='AVAILABILITY' and Reference=='TARGET'").to_csv(out/"M04_threshold_example.csv",index=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit")
    parser.add_argument("--cycles")
    parser.add_argument("--scenario")
    parser.add_argument("--out",type=Path,default=Path("07_Reporting_Audit_Results"))
    args=parser.parse_args()
    cwd=Path.cwd()
    roots=[base / sub for base in (cwd,*cwd.parents) for sub in ("","methods","04_Results","04_results")]
    audit=args.audit or resolve("01_Temporal_Audit_Results.zip",roots,("01_Temporal_Audit","01_Temporal_Audit_Results"))
    cycles=args.cycles or resolve("02_Operating_Regime_Results.zip",roots,("02_Operating_Regime_Analysis","02_Operating_Regime_Results"))
    scenario=args.scenario or resolve("03_OEE_Scenario_Results.zip",roots,("03_OEE_Scenario_Model","03_OEE_Scenario_Results"))
    compute(audit,cycles,scenario,args.out)
