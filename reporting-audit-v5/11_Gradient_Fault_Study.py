"""Synthetic count-check sensitivity: noise, product mix and reference drift.

No industrial inputs. Each seed has independent historical and evaluation
segments. The same evaluation truth is used across nested dropout levels;
trials (not dropout levels) are the independent Monte Carlo units.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

N_TRIALS = 500
LEVELS = np.arange(0, 0.401, .05)
UPPERS = [1.10, 1.15, 1.25, 1.35, 1.50]
REGIMES = {
    'stable_low_noise': (.05, .30, 1.0),
    'stable_high_noise': (.20, .30, 1.0),
    'mix_shift': (.20, .70, 1.0),
    'genuine_slowdown': (.20, .30, None),
    'mix_and_slowdown': (.20, .70, None),
}


def segment_window(rng, cv, mixture, factor):
    """48 segments, 6–20 completions each; one product type per segment.

    Products have mean physical cycles 120 and 180 s. Lognormal durations
    have specified CV. The machining interval includes a terminal partial
    cycle. Strict consecutive spacing excludes the first completion.
    """
    lengths = rng.integers(6, 21, size=48)
    types = rng.random(48) < mixture
    product = np.repeat(types, lengths)
    mean = np.where(product, 180., 120.) * factor
    sigma = np.sqrt(np.log1p(cv**2))
    durations = mean * rng.lognormal(-sigma*sigma/2, sigma, size=len(mean))
    first = np.r_[0, np.cumsum(lengths)[:-1]]
    strict = np.ones(len(mean), dtype=bool); strict[first] = False
    residual = rng.uniform(0, .8, size=48) * np.where(types, 180., 120.) * factor
    return durations.sum()+residual.sum(), durations[strict], product


def simulate(trials=N_TRIALS):
    rows=[]
    for j,(regime,(cv,mix,speed)) in enumerate(REGIMES.items()):
        for i in range(trials):
            rng=np.random.default_rng(np.random.SeedSequence([202701, j, i]))
            mh,hist,hprod=segment_window(rng,cv,.30,1.)
            historical_median=np.median(hist)
            factor=speed if speed is not None else rng.uniform(1.10,1.25)
            m,_,product=segment_window(rng,cv,mix,factor)
            # Independent Bernoulli dropout per completion, nested across doses.
            u=rng.random(len(product))
            for loss in LEVELS:
                kept=(u>=loss).sum()
                ratio=m/kept/historical_median
                rows.append(dict(Regime=regime,Trial=i,Loss_pct=round(100*loss),CV=cv,
                                 Target_mix=mix,Actual_mix=product.mean(),Speed_factor=factor,
                                 History_P50=historical_median,Truth_count=len(product),
                                 Recorded_count=kept,Realized_loss_pct=100*(1-kept/len(product)),Ratio=ratio))
    data=pd.DataFrame(rows)
    rates=[]
    for (regime,loss),g in data.groupby(['Regime','Loss_pct'],sort=False):
        for upper in UPPERS:
            # Two-sided original check, with lower bound fixed at 0.80.
            k=int(((g.Ratio<.80)|(g.Ratio>upper)).sum())
            n=len(g); p=k/n; z=1.959963984540054
            center=(p+z*z/(2*n))/(1+z*z/n)
            half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
            rates.append(dict(Regime=regime,Loss_pct=loss,Upper=upper,Trials=n,Flags=k,Rate=p,
                              Wilson_low=max(0,center-half),Wilson_high=min(1,center+half),
                              Median_ratio=g.Ratio.median()))
    return data,pd.DataFrame(rates)


def draw(rates,path):
    colors=['#212121','#0072B2','#009E73','#D55E00','#8C5286']
    labels=['Stable, 5% CV','Stable, 20% CV','Mix shift','Real slowdown','Both changes']
    plt.rcParams.update({'font.size':9,'axes.labelsize':9,'axes.titlesize':9,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'axes.spines.top':False,'axes.spines.right':False,'font.family':'DejaVu Sans'})
    fig,ax=plt.subplots(2,1,figsize=(3.42,4.35))
    for (regime,lab,col,mark) in zip(REGIMES,labels,colors,['o','s','^','D','v']):
        q=rates[(rates.Regime==regime)&(rates.Upper==1.25)].sort_values('Loss_pct')
        ax[0].plot(q.Loss_pct,q.Rate,marker=mark,color=col,label=lab,ms=3,lw=1.3)
        ax[0].fill_between(q.Loss_pct.to_numpy(),q.Wilson_low.to_numpy(),q.Wilson_high.to_numpy(),color=col,alpha=.09)
        q=rates[(rates.Regime==regime)&(rates.Loss_pct==0)].sort_values('Upper')
        ax[1].plot(q.Upper,q.Rate,marker=mark,color=col,ms=3,lw=1.3)
    ax[0].set(xlabel='Injected counter loss (%)',ylabel='Flag rate',title='(a) Detection at upper limit 1.25',ylim=(-.04,1.04))
    ax[1].set(xlabel='Upper count-ratio limit',ylabel='False-alarm rate',title='(b) No counter loss',ylim=(-.04,1.04),xticks=UPPERS)
    for a in ax:
        a.yaxis.set_major_formatter(PercentFormatter(1));a.set_yticks([0,.25,.5,.75,1]);a.grid(axis='y',color='.87',lw=.5)
    fig.legend(*ax[0].get_legend_handles_labels(),loc='upper center',ncol=2,frameon=False,bbox_to_anchor=(.5,1.005),columnspacing=.7,handletextpad=.4)
    fig.subplots_adjust(left=.19,right=.98,bottom=.115,top=.79,hspace=.69)
    fig.savefig(path,dpi=380);plt.close(fig)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--trials',type=int,default=N_TRIALS)
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    data,rates=simulate(args.trials);data.to_csv(args.out/'gradient_trials.csv',index=False);rates.to_csv(args.out/'gradient_rates.csv',index=False)
    draw(rates,args.out/'gradient_detection.png')
    print(rates.query('Upper==1.25').pivot(index='Loss_pct',columns='Regime',values='Rate').to_string())
    print('\nFalse alarms by upper threshold\n',rates.query('Loss_pct==0').pivot(index='Upper',columns='Regime',values='Rate').to_string())
