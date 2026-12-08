"""Render the fixed-support contrast and nearby-date placebo pairs."""
import argparse,json
from pathlib import Path
import matplotlib.pyplot as plt

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('audit',type=Path)
p.add_argument('output',type=Path)
a=p.parse_args()
x=json.loads(a.audit.read_text())['tests']['snr30_berv5_modified0']
k='switch_minus_mean_controls'
labels=['Within 2024','Within 2025','2024 vs 2025']
groups=[[p[k] for p in x['same_era_placebos'][era]['pairs'].values()] for era in ('pre','post')]+[[p[k] for p in x['pair_results_m_s'].values()]]
fig,ax=plt.subplots(figsize=(7.2,4.1),layout='constrained')
for i,g in enumerate(groups):
    if not g:continue
    offsets=[.13*(j/max(len(g)-1,1)-.5) for j in range(len(g))]
    ax.scatter(g,[i+d for d in offsets],c='#323232' if i==2 else '#888888',s=34)
    ax.plot(sum(g)/len(g),i,'D',color='black',markersize=6)
ax.axvline(0,color='#7b7b7b',ls='--',lw=1)
ax.set(yticks=range(3),yticklabels=labels,
       xlabel='Band contrast, earlier minus later (m/s)',
       title='HD 185144: the cross-era band shift exceeds nearby-date checks',ylim=(-.22,2.22))
ax.text(.02,.025,'Dots: date pairs   •   Diamonds: group means',transform=ax.transAxes,fontsize=9)
plt.savefig(a.output,dpi=150)
