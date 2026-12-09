"""Draws the six charts from the data snapshot. Requires matplotlib.  Usage: python3 charts/make_charts.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import reproduce as R
from datetime import datetime, timedelta, date
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from matplotlib import font_manager as fm
for f in fm.findSystemFonts():
    if "Inter" in f:
        try: fm.fontManager.addfont(f)
        except Exception: pass
plt.rcParams.update({"font.family":"Inter","font.size":10,"axes.spines.top":False,"axes.spines.right":False,"axes.spines.left":False,
    "axes.edgecolor":"#cfcfcf","axes.grid":True,"axes.grid.axis":"y","grid.color":"#e7e7e7","grid.linewidth":0.8,"axes.axisbelow":True,
    "xtick.color":"#666666","ytick.color":"#666666","ytick.left":False,"xtick.major.size":3,"text.color":"#191919","axes.labelcolor":"#666666",
    "figure.facecolor":"white","axes.facecolor":"white","savefig.facecolor":"white"})
BLUE,ORANGE,GRAY,INK,INK2="#257de0","#f47230","#9a9a9a","#191919","#666666"
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"")
SRC=f"Data: AirCasting (Gulf States Newsroom monitors) and EPA AirNow hourly files, July 22 to {R.END_LABEL}, 2026. PM2.5 in µg/m³."
mean=R.mean
J=R.between(R.load_airbeam("story_monitor"),None,R.END); sites=R.load_sites(); off=R.load_official()
stt,_=R.site_stats(off,sites,R.OFF_END)
seven=sorted([a for a in stt if stt[a]["cov"]>=.75 and stt[a]["miles"]<=150],key=lambda a:stt[a]["miles"])
def loc(a): return {R.central(t):v for t,v in off[a].items() if R.OFF_START<=t<=R.OFF_END}
L={a:loc(a) for a in seven}; mon=L[R.MONROE]; jh=R.hourly_means(J); jmean=mean(v for _,v in J)
PUB=datetime(2026,11,23)
def frame(title,sub,figsize=(8,4.6),top=0.80):
    fig,ax=plt.subplots(figsize=figsize,dpi=200)
    fig.subplots_adjust(left=0.07,right=0.955,top=top,bottom=0.16)
    fig.text(0.03,0.955,title,fontsize=14.5,fontweight="semibold",va="top",color=INK)
    fig.text(0.03,0.885,sub,fontsize=10,va="top",color=INK2)
    fig.text(0.03,0.025,SRC,fontsize=7.2,color="#8a8a8a",va="bottom")
    return fig,ax
def datefmt(ax):
    ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(datetime(2026,7,20),R.END+timedelta(days=3))

# ---- 1. nearby monitors
rows=[(f"{stt[a]['site'].replace('Capitol','Capitol, Baton Rouge')}, {stt[a]['state']}  ·  {stt[a]['miles']:.0f} mi",stt[a]["avg"],False) for a in seven]
rows.append(("Holly Ridge  ·  newsroom monitor in the story",jmean,True)); rows.sort(key=lambda r:r[1])
fig,ax=frame("The newsroom's monitor reads like the official monitors around it",f"Average PM2.5, July 22 to {R.END_LABEL}, 2026. Official monitors are the seven reporting within 150 miles of Holly Ridge.",figsize=(8,4.6),top=0.80)
fig.subplots_adjust(left=0.41,right=0.93,bottom=0.17)
y=range(len(rows))
ax.barh(list(y),[r[1] for r in rows],height=0.52,color=[BLUE if r[2] else "#b9b9b9" for r in rows])
ax.set_yticks(list(y)); ax.set_yticklabels([r[0] for r in rows],fontsize=9.6,color=INK)
for lab,r in zip(ax.get_yticklabels(),rows):
    if r[2]: lab.set_fontweight("semibold")
for i,r in enumerate(rows): ax.text(r[1]+0.15,i,f"{r[1]:.1f}",va="center",fontsize=10,fontweight="semibold" if r[2] else "normal",color=INK,zorder=6,bbox=dict(facecolor="white",edgecolor="none",pad=1.2))
ax.grid(False); ax.set_xlim(0,12.6); ax.set_xticks([0,3,6,9,12]); ax.tick_params(axis="y",length=0)
ax.plot([9,9],[-0.6,len(rows)-0.42],color="#666666",lw=0.8,zorder=3); ax.text(9,len(rows)-0.36,"9 = EPA annual standard",fontsize=8,color=INK2,ha="center",va="bottom")
ax.set_ylim(-0.6,len(rows)+0.05)
fig.savefig(OUT+"1_nearby_monitors.png"); plt.close(fig)

# ---- 2. weekly vs region
def wk(t): d=t.date() if isinstance(t,datetime) else t; return d-timedelta(days=d.weekday())
def weekly(h,need):
    g=defaultdict(list)
    for t,v in h: g[wk(t)].append(v)
    return {k:mean(v) for k,v in g.items() if len(v)>=need}
jw=weekly(J,0.5*7*1440); ow={a:weekly(L[a].items(),0.5*168) for a in seven}
weeks=sorted(set().union(*[set(x) for x in ow.values()]))
weeks=[w for w in weeks if date(2026,7,27)<=w<=R.END.date()-timedelta(days=6)]
lo=[min(ow[a][w] for a in seven if w in ow[a]) for w in weeks]; hi=[max(ow[a][w] for a in seven if w in ow[a]) for w in weeks]
mid=lambda w: datetime(w.year,w.month,w.day)+timedelta(days=3.5)
fig,ax=frame("Holly Ridge rose and fell with the rest of the region","Weekly average PM2.5. The shaded band spans the seven official monitors within 150 miles.",top=0.74)
ax.fill_between([mid(w) for w in weeks],lo,hi,color="#d9d9d9",alpha=0.75,lw=0,label="Range of the seven official monitors")
h2_=None
ax.plot([mid(w) for w in weeks],[ow[R.MONROE].get(w,float("nan")) for w in weeks],color=ORANGE,lw=2,label="Monroe, official monitor 23 miles away",solid_capstyle="round")
ax.plot([mid(w) for w in weeks],[jw.get(w,float("nan")) for w in weeks],color=BLUE,lw=2.4,label="Newsroom monitor in the story",solid_capstyle="round")
gapw=[w for w in weeks if w not in jw]
if gapw: ax.text(mid(gapw[0])+timedelta(days=3.5),3.1,"newsroom monitor\noffline Sept. 11–24",fontsize=7.6,color=INK2,ha="center",va="bottom")
ax.set_ylim(0,18); ax.set_yticks([0,3,6,9,12,15,18]); datefmt(ax)
hd,lb=ax.get_legend_handles_labels(); order=[2,1,0]
ax.legend([hd[i] for i in order],["Newsroom monitor in the story","Monroe, official monitor 23 miles away","Range of the seven official monitors"],loc="lower left",bbox_to_anchor=(-0.012,1.0),ncol=3,frameon=False,fontsize=8.4,handlelength=1.5,columnspacing=1.4,borderaxespad=0.2)
fig.savefig(OUT+"2_weekly_vs_region.png"); plt.close(fig)
print("weekly gap weeks:",gapw)

# ---- 3. story's test on Monroe  /  4. running average
def cum(h_items):
    xs,share,avg=[],[],[]; n=k=0; s=0.0; items=sorted(h_items); day=None
    out={}
    for t,v in items:
        n+=1; k+= v>=9; s+=v; out[t.date()]=(100*k/n,s/n)
    return out
cj=cum(jh.items()); cm=cum(mon.items())
# Story monitor running average of all readings by day end
ra={}; rah={}; s=n=0
for t,v in J: s+=v; n+=1; ra[t.date()]=s/n; rah[t.replace(second=0)]=s/n
days=[d for d in sorted(cj) if d>=date(2026,7,29)]
dt=lambda d: datetime(d.year,d.month,d.day,23,59)
fig,ax=frame("By the story's own test, Monroe scores higher than Holly Ridge","Share of hours since July 22 with PM2.5 at or above 9, as it stood on each date.")
ax.axhline(68,color="#666666",lw=0.8); ax.text(datetime(2026,11,20),69.2,"68%: the figure the story reports",fontsize=8.4,color=INK2,ha="right",va="bottom")
ax.plot([dt(d) for d in days if d in cm],[cm[d][0] for d in days if d in cm],color=ORANGE,lw=2,label="Monroe, official monitor 23 miles away")
ax.plot([dt(d) for d in days],[cj[d][0] for d in days],color=BLUE,lw=2.4,label="Newsroom monitor in the story")
pd_=date(2026,11,23)
ax.axvline(dt(pd_),color="#bdbdbd",lw=0.8); ax.text(dt(pd_)-timedelta(days=1.5),97,"story published\nNov. 23",fontsize=8.2,color=INK2,ha="right",va="top")
for d_,c,val,dy in [(pd_,ORANGE,cm[pd_][0],4.2),(pd_,BLUE,cj[pd_][0],-6.5)]:
    ax.plot([dt(d_)],[val],"o",ms=6.5,color=c,mec="white",mew=1.6,zorder=5); ax.text(dt(d_)-timedelta(days=1.5),val+dy,f"{val:.0f}%",fontsize=9.5,fontweight="semibold",ha="right",va="center")
ax.set_ylim(0,100); ax.set_yticks([0,20,40,60,80,100]); ax.set_yticklabels(["0","20","40","60","80","100%"]); datefmt(ax)
ax.legend(loc="lower left",frameon=False,fontsize=8.8,handlelength=1.6)
fig.savefig(OUT+"3_story_test_monroe.png"); plt.close(fig)
print("share at pub J/M:",cj[pd_][0],cm[pd_][0],"| Aug 31:",cj[date(2026,8,31)][0],cm[date(2026,8,31)][0])

days4=[d for d in sorted(ra) if d>=date(2026,7,24)]
fig,ax=frame("The story's 11.8 average doesn't match the full data","Average of every reading from the monitor in the story since installation on July 22, as it stood on each date.")
ax.axhline(11.8,color="#666666",lw=0.8); ax.text(datetime(2026,11,20),11.9,"11.8: the average the story reports",fontsize=8.4,color=INK2,ha="right",va="bottom")
T0=J[0][0]+timedelta(days=2); hx=[t for t in sorted(rah) if t>=T0]
ax.plot(hx,[rah[t] for t in hx],color=BLUE,lw=2.4)
ax.axvline(dt(pd_),color="#bdbdbd",lw=0.8); ax.text(dt(pd_)-timedelta(days=1.5),7.25,"story published\nNov. 23",fontsize=8.2,color=INK2,ha="right",va="bottom")
ax.plot([dt(pd_)],[ra[pd_]],"o",ms=6.5,color=BLUE,mec="white",mew=1.6,zorder=5); ax.text(dt(pd_)-timedelta(days=1.5),ra[pd_]+0.42,f"{ra[pd_]:.1f}",fontsize=9.5,fontweight="semibold",ha="right")
pk=max(hx,key=lambda t:rah[t]); ax.plot([pk],[rah[pk]],"o",ms=6.5,color=BLUE,mec="white",mew=1.6,zorder=5); ax.text(pk+timedelta(days=2.5),rah[pk]+0.05,f"peak after the first two days: {rah[pk]:.1f}, on July {pk.day}",fontsize=9.5,fontweight="semibold",ha="left",va="center")
ax.set_ylim(7,13); ax.set_yticks([7,8,9,10,11,12,13]); datefmt(ax)
fig.text(0.955,0.025,"Vertical axis starts at 7.",fontsize=7.2,color="#8a8a8a",ha="right",va="bottom")
fig.savefig(OUT+"4_running_average.png"); plt.close(fig)
print("peak:",pk,rah[pk],"pub",ra[pd_])

# ---- 5. four monitors
def daily(name):
    rows=R.between(R.load_airbeam(name),None,R.END); g=defaultdict(list)
    for t,v in rows: g[t.date()].append(v)
    return {k:mean(v) for k,v in g.items() if len(v)>=720}
dj=daily("story_monitor"); others={n:daily(n) for n in ("unit_1969379","unit_1969363","unit_1969351")}
alld=[date(2026,7,22)+timedelta(days=i) for i in range((R.END.date()-date(2026,7,22)).days+1)]
fig,ax=frame("The newsroom's other three monitors read less than half as high","Daily average PM2.5 at each of the four Holly Ridge units. The story reports figures from one.")
first=True
for n,d in others.items():
    ax.plot([datetime(x.year,x.month,x.day,12) for x in alld],[d.get(x,float("nan")) for x in alld],color=GRAY,lw=1.5,label="The three other units" if first else None); first=False
ax.plot([datetime(x.year,x.month,x.day,12) for x in alld],[dj.get(x,float("nan")) for x in alld],color=BLUE,lw=2,label="Newsroom monitor in the story")
ax.set_ylim(0,24); ax.set_yticks([0,4,8,12,16,20,24]); datefmt(ax)
ax.legend(loc="upper right",frameon=False,fontsize=8.8,handlelength=1.6)
fig.savefig(OUT+"5_four_monitors.png"); plt.close(fig)

# ---- 6. daily vs 24-hour standard
fig,ax=frame("No day came close to EPA's daily limit","Daily average PM2.5 at the newsroom monitor in the story. EPA's short-term standard is a 24-hour average of 35.")
xs=[datetime(x.year,x.month,x.day,12) for x in alld if x in dj]
ax.bar(xs,[dj[x.date()] for x in xs],width=0.72,color=BLUE,lw=0)
ax.axhline(35,color="#666666",lw=0.9); ax.text(datetime(2026,7,22),35.6,"35: EPA 24-hour standard",fontsize=8.6,color=INK2,ha="left",va="bottom")
top=max(dj,key=dj.get); ax.text(datetime(top.year,top.month,top.day,12)+timedelta(days=2),dj[top]+0.3,f"highest day: {dj[top]:.1f} on Aug. {top.day}",fontsize=9.5,fontweight="semibold",ha="left",va="bottom")
ax.set_ylim(0,40); ax.set_yticks([0,10,20,30,40]); datefmt(ax)
fig.savefig(OUT+"6_daily_vs_standard.png"); plt.close(fig)
print("top day",top,dj[top],"days plotted",len(xs))
