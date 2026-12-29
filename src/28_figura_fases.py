# -*- coding: utf-8 -*-
"""28 · Figura 1 del artículo: fases de la metodología (español o inglés según config.yaml)."""
import numpy as np, matplotlib
import os
from common import load_config, out_dir
cfg = load_config(); EN = os.environ.get("RENACYT_IDIOMA", "es") == "en"
def L(es, en): return en if EN else es
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyArrowPatch, Arc, FancyBboxPatch
plt.rcParams["font.family"]="DejaVu Sans"
R=1.0
def hexpts(cx,cy,r=R):
    a=np.deg2rad(np.arange(0,360,60))
    return np.c_[cx+r*np.cos(a), cy+r*np.sin(a)]
steps=[
 ("a",L("Obtención\nde los datos","Data\ncollection"),L("Reporte público del RENACYT\ncorte al 3/11/2026\n15 800 registros","Public RENACYT report\ncut-off 3 Nov 2026\n15 800 records"),"#E8A317",0.0,1.1),
 ("b",L("Depuración","Cleaning"),L("−12 registros con errores\n−185 Investigadores Distinguidos\nn = 15 603 en riesgo","−12 records with errors\n−185 Distinguished Researchers\nn = 15 603 at risk"),"#E07B39",1.95,0.0),
 ("c",L("Reconstrucción\ny validación","Reconstruction\nand validation"),L("Historial → nivel de partida,\nprimer ascenso y censura\nValidación: 99,96 % y 99,4 %","History → starting level,\nfirst promotion and censoring\nValidation: 99.96% and 99.4%"),"#C8384A",3.9,1.1),
 ("d",L("Análisis de\nsupervivencia\ny de trayectorias","Survival and\ntrajectory\nanalysis"),L("Objetivo (a) · H1\nObjetivo (b) · H2\nTrayectorias (AFMD)","Objective (a) · H1\nObjective (b) · H2\nTrajectories (DMFA)"),"#B0287A",5.85,0.0),
 ("e",L("Robustez y\nsensibilidad","Robustness and\nsensitivity"),L("Salidas · faltantes · cohortes\nedad · origen 2018\nSchoenfeld · E-value","Exits · missing data · cohorts\nage · 2018 origin\nSchoenfeld · E-value"),"#6B3A8C",7.8,1.1),
]
fig,ax=plt.subplots(figsize=(15,9.2))
ax.set_xlim(-1.3,9.1); ax.set_ylim(-3.75,2.95); ax.set_aspect("equal"); ax.axis("off")
for i,(l,t,d,c,x,y) in enumerate(steps):
    ax.add_patch(Polygon(hexpts(x,y),closed=True,fc="white",ec=c,lw=4.5,joinstyle="round",zorder=3))
    ax.text(x,y+0.42,t,ha="center",va="center",fontsize=11.5,weight="bold",color="#222",zorder=4,linespacing=1.15)
    ax.text(x,y-0.30,d,ha="center",va="center",fontsize=7.6,color="#333",zorder=4,linespacing=1.25)
    lx,ly=(x-0.62,y+0.98) if y>0.5 else (x-0.62,y-0.98)
    ax.text(lx,ly,l,fontsize=13,weight="bold",color=c,ha="center",va="center")
# arrows between consecutive steps
for (l1,_,_,c1,x1,y1),(l2,_,_,c2,x2,y2) in zip(steps[:-1],steps[1:]):
    v=np.array([x2-x1,y2-y1]); u=v/np.linalg.norm(v)
    p1=np.array([x1,y1])+u*0.98; p2=np.array([x2,y2])-u*0.98
    ax.add_patch(FancyArrowPatch(tuple(p1),tuple(p2),arrowstyle="-|>",mutation_scale=16,lw=1.6,color="#333",zorder=5))
# methods ring under d
cx,cy,rr=5.85,-2.55,0.85
cols=["#B0287A","#E07B39","#E8A317","#3C9A8F","#2E5E9E","#6B3A8C","#7A7A7A"]
meths=L(["Kaplan-Meier\ny log-rank","Cox M1→M3","RMST\n(4 años)","AFT","Diferencias\nabsolutas","Cox por\ntramos","AFMD\n(trayectorias)"],["Kaplan-Meier\nand log-rank","Cox M1→M3","RMST\n(4 years)","AFT","Absolute\ndifferences","Piecewise\nCox","DMFA\n(trajectories)"])
for k,(m,cc) in enumerate(zip(meths,cols)):
    st=360/len(meths); a0=90-k*st
    ax.add_patch(Arc((cx,cy),2*rr,2*rr,theta1=a0-st+2,theta2=a0+2,color=cc,lw=7,zorder=2))
    ang=np.deg2rad(a0-st/2); tx,ty=cx+(rr+0.62)*np.cos(ang),cy+(rr+0.42)*np.sin(ang)
    ax.text(tx,ty,m,ha="center",va="center",fontsize=7.8,zorder=5,bbox=dict(boxstyle="round,pad=0.25",fc="white",ec="#999",lw=0.6))
ax.text(cx,cy,L("Métodos de\nanálisis\n(n = 15 603)","Analysis\nmethods\n(n = 15 603)"),ha="center",va="center",fontsize=8.6,weight="bold",color="#333")
ax.plot([5.85,5.85],[-0.87,-1.7],color="#B0287A",lw=2,zorder=1)
# phase brackets on top
def br(x0,x1,label,c,y=2.45):
    ax.plot([x0,x0,x1,x1],[y-0.1,y,y,y-0.1],color=c,lw=1.8)
    ax.text((x0+x1)/2,y+0.07,label,ha="center",va="bottom",fontsize=10.5,weight="bold",color=c)
br(-0.9,2.85,L("Fase 1 · Obtención y depuración de los datos","Phase 1 · Data collection and cleaning"),"#C06A1E")
br(3.05,4.75,L("Fase 2 · Reconstrucción y validación","Phase 2 · Reconstruction and validation"),"#C8384A")
br(4.95,8.7,L("Fase 3 · Análisis estadístico","Phase 3 · Statistical analysis"),"#6B3A8C")
plt.tight_layout()
fd = out_dir(cfg, "figures")
plt.savefig(fd / "articulo_fig1.png",dpi=300,bbox_inches="tight",facecolor="white")
plt.savefig(fd / "articulo_fig1.pdf",bbox_inches="tight",facecolor="white")
