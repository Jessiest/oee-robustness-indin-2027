"""Readable case figure and reporting-audit flowchart. Case inputs are private."""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

def flow(out):
    fig,ax=plt.subplots(figsize=(3.42,2.52));ax.set_xlim(0,1);ax.set_ylim(0,1);ax.axis('off')
    def box(x,y,w,h,txt,fc='white',fs=9):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.015,rounding_size=.018',edgecolor='.2',facecolor=fc,lw=.8))
        ax.text(x+w/2,y+h/2,txt,ha='center',va='center',fontsize=fs)
    def arrow(a,b):ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='->',lw=.8,color='.2',shrinkA=2,shrinkB=2))
    box(.08,.84,.84,.12,'State logs + counters + metadata','#eee')
    box(.08,.64,.84,.13,'1. Check time support   2. Check counts')
    box(.08,.44,.84,.13,'3. Verify unit/reference   4. Set stop rules')
    box(.08,.24,.84,.13,'5. Test comparison stability')
    for y in (.84,.64,.44):arrow((.5,y),(.5,y-.07))
    arrow((.5,.24),(.25,.155));arrow((.5,.24),(.75,.155))
    box(.035,.025,.43,.12,'Supported:\nreport with scope','#e6e6e6')
    box(.535,.025,.43,.12,'Flag / unknown:\nqualify or withhold','#e6e6e6')
    fig.subplots_adjust(.02,.015,.98,.99);fig.savefig(out,dpi=380);plt.close(fig)

def weekly(temporal,out):
    w=pd.read_csv(temporal/'weekly_diagnostics.csv')
    plt.rcParams.update({'font.size':9,'axes.labelsize':9,'axes.titlesize':9,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'axes.spines.top':False,'axes.spines.right':False,'font.family':'DejaVu Sans'})
    fig,ax=plt.subplots(2,1,figsize=(3.42,3.4))
    for m,c,marker in zip(['M01','M03','M04'],['#252525','#0072B2','#B44C23'],['o','s','^']):
        z=w[w.Machine_ID.eq(m)].sort_values('Week')
        ax[0].plot(z.Week,z.Target_pct,color=c,marker=marker,ms=3.5,lw=1.3,label=m)
        ax[0].plot(z.Week,z.Net_wait_pct,color=c,marker=marker,ms=3.5,lw=1.1,ls='--',mfc='white')
        ax[1].plot(z.Week,z.Good_pieces_h,color=c,marker=marker,ms=3.5,lw=1.3)
    for a in ax:
        a.axvspan(4.5,5.5,color='#E5E5E5',alpha=.7,zorder=0);a.set_xticks(sorted(w.Week.unique()));a.grid(axis='y',color='.87',lw=.5);a.set_axisbelow(True)
    ax[0].set_ylabel('Target score (%)'); ax[0].set_title('(a) Gross (solid); without waits (dashed)',loc='left')
    ax[0].legend(loc='lower left',ncol=3,frameon=False,bbox_to_anchor=(0,1.15),borderaxespad=0)
    ax[1].set_ylabel('Good pieces/h');ax[1].set_title('(b) Recorded throughput',loc='left');ax[1].set_xlabel('Evaluation week')
    fig.subplots_adjust(left=.18,right=.98,bottom=.14,top=.81,hspace=.50)
    fig.savefig(out,dpi=380,facecolor='white');plt.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--temporal',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);flow(a.out/'audit_flow.png');weekly(a.temporal,a.out/'weekly_v5.png')
