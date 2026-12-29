"""Draw the three-panel weekly / gap figure for any authorized 07/08 outputs."""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def draw(aggregates, temporal, output):
    w=pd.read_csv(temporal/'weekly_diagnostics.csv')
    g=pd.read_csv(aggregates/'pooled_metrics.csv').query("Policy=='Gross'")
    machines=['M01','M03','M04']; colors=['#252525','#0072B2','#B44C23']; markers=['o','s','^']
    plt.rcParams.update({'font.size':8,'axes.labelsize':8,'axes.titlesize':8,'xtick.labelsize':7,'ytick.labelsize':7,'legend.fontsize':7,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
    fig,ax=plt.subplots(3,1,figsize=(3.42,5.1),gridspec_kw={'height_ratios':[1.1,.9,.9]})
    for m,c,marker in zip(machines,colors,markers):
        z=w[w.Machine_ID.eq(m)].sort_values('Week')
        ax[0].plot(z.Week,z.Target_pct,color=c,marker=marker,ms=3,lw=1.15,label=m)
        ax[0].plot(z.Week,z.Net_wait_pct,color=c,marker=marker,ms=3,lw=1,ls='--',mfc='white')
        ax[1].plot(z.Week,z.Good_pieces_h,color=c,marker=marker,ms=3,lw=1.15)
        q=g[g.Machine_ID.eq(m)].set_index('Support').reindex(['BASE','GAPS_GT_12H','GAPS_GT_4H','GAPS_GT_1H'])
        ax[2].plot(range(4),q.Target_pct,color=c,marker=marker,ms=3,lw=1.15)
    for a in ax[:2]:
        a.axvspan(4.5,5.5,color='#E5E5E5',alpha=.7,zorder=0);a.set_xticks(sorted(w.Week.unique()));a.set_xlabel('Evaluation week')
    ax[0].set_ylabel('Target score (%)'); ax[0].set_title('(a) Gross (solid) and wait-excluded (dashed)',loc='left',pad=4)
    ax[0].legend(loc='lower left',ncol=3,frameon=False,bbox_to_anchor=(0,1.10),borderaxespad=0)
    ax[1].set_ylabel('Good pieces/h');ax[1].set_title('(b) Recorded throughput, gross time',loc='left')
    ax[2].set_ylabel('Gross target score (%)');ax[2].set_xticks(range(4),['None','>12 h','>4 h','>1 h']);ax[2].set_xlabel('Original state intervals excluded');ax[2].set_title('(c) Matched gap sensitivity',loc='left')
    for a in ax:a.grid(axis='y',color='.87',lw=.5);a.set_axisbelow(True)
    fig.subplots_adjust(left=.18,right=.98,bottom=.10,top=.89,hspace=.74)
    fig.savefig(output,dpi=380,facecolor='white');plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--aggregates',type=Path,required=True);p.add_argument('--temporal',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();draw(a.aggregates,a.temporal,a.out)
