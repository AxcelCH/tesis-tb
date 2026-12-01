import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
G="#7A1F2B"; O="#C9A227"; GR="#5B5B5B"; FD="#FBF8F3"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":15,"axes.spines.top":False,"axes.spines.right":False,"figure.facecolor":FD,"axes.facecolor":FD})
def lab(ax,bars,fmt="{:.3f}"):
    for b in bars: ax.text(b.get_x()+b.get_width()/2,b.get_height()+0.015,fmt.format(b.get_height()),ha="center",va="bottom",fontsize=14,fontweight="bold")
# A: AUC interno vs externo
f,ax=plt.subplots(figsize=(10,5.6)); import numpy as np
m=["YOLO11s\n(detector)","DenseNet-121","EfficientNet-B0"]; i=[0.982,0.997,1.000]; e=[0.955,0.747,0.634]; x=np.arange(3); w=.36
lab(ax,ax.bar(x-w/2,i,w,color=GR,label="Test interno (TBX11K)")); lab(ax,ax.bar(x+w/2,e,w,color=[G,O,O],label="Prueba externa (Shenzhen + Montgomery)"))
ax.set_xticks(x,m); ax.set_ylim(0.5,1.08); ax.set_ylabel("AUC"); ax.axhline(0.5,color="k",lw=.8)
ax.legend(frameon=False,loc="upper center",bbox_to_anchor=(0.5,-0.13),ncol=2,fontsize=12); None
f.tight_layout(); f.savefig("auc_interno_externo.png",dpi=160)
# B: localización
f,axs=plt.subplots(1,2,figsize=(10,5.2))
for ax,(t,v) in zip(axs,[("Pointing game",[0.592,0.925]),("IoU medio",[0.200,0.538])]):
    lab(ax,ax.bar(["Grad-CAM\nEfficientNet-B0","YOLO11s"],v,color=[O,G],width=.55)); ax.set_ylim(0,1.05); ax.set_title(t,fontweight="bold")
axs[0].axhline(0.70,ls="--",color=GR,lw=1.2); axs[0].text(-0.3,0.73,"meta 0.70",fontsize=12,color=GR)
None
f.tight_layout(); f.savefig("localizacion.png",dpi=160)
# C: fuga
f,axs=plt.subplots(1,2,figsize=(10,5.2))
for ax,(t,v,lo) in zip(axs,[("AP50 del detector",[0.663,0.698],0.6),("AUC por imagen",[0.982,0.989],0.95)]):
    bars=ax.bar(["Partición\nsin fuga","Partición\ningenua"],v,color=[G,O],width=.55); ax.set_ylim(lo,max(v)+(max(v)-lo)*0.35); ax.set_title(t,fontweight="bold")
    for b in bars: ax.text(b.get_x()+b.get_width()/2,b.get_height()+(max(v)-lo)*0.04,f"{b.get_height():.3f}",ha="center",fontsize=14,fontweight="bold")
None
f.tight_layout(); f.savefig("fuga.png",dpi=160)
# D: NIH
f,ax=plt.subplots(figsize=(10,5.6)); x=np.arange(2); w=.36
lab(ax,ax.bar(x-w/2,[0.967,0.913],w,color=GR,label="Umbral de validación (0.194)")); lab(ax,ax.bar(x+w/2,[0.745,0.620],w,color=G,label="Umbral recalibrado en Shenzhen/Montgomery"))
ax.axhline(0.70,ls="--",color=O,lw=2); ax.text(1.55,0.715,"meta OMS 0.70",color="#8a6d0b",ha="right",fontsize=12)
ax.set_xticks(x,["Sin hallazgos (n = 1000)","Hallazgos parecidos a TB (n = 1000)"]); ax.set_ylim(0,1.1); ax.set_ylabel("Especificidad")
ax.legend(frameon=False,loc="upper center",bbox_to_anchor=(0.5,-0.13),ncol=2,fontsize=12); None
f.tight_layout(); f.savefig("nih.png",dpi=160)
# E: recalibracion
f,ax=plt.subplots(figsize=(10,5.6))
cats=["Sensibilidad","Especificidad"]; a=[0.652,0.988]; b=[0.930,0.809]; x=np.arange(2)
lab(ax,ax.bar(x-w/2,a,w,color=GR,label="Umbral de TBX11K (sin ajustar)")); lab(ax,ax.bar(x+w/2,b,w,color=G,label="Recalibrado con 100 radiografías locales"))
ax.axhline(0.90,xmin=0.02,xmax=0.48,ls="--",color=O,lw=2); ax.axhline(0.70,xmin=0.52,xmax=0.98,ls="--",color=O,lw=2)
ax.text(-0.45,0.86,"meta 0.90",color="#8a6d0b",fontsize=12); ax.text(1.22,0.66,"meta 0.70",color="#8a6d0b",fontsize=12)
ax.set_xticks(x,cats); ax.set_ylim(0,1.15); ax.legend(frameon=False,loc="upper center",bbox_to_anchor=(0.5,-0.09),ncol=2,fontsize=12)
None
f.tight_layout(); f.savefig("recalibracion.png",dpi=160)
