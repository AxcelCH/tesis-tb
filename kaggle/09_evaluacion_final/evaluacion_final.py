"""
EXP-009 · Evaluación final con intervalos de confianza (CE2–CE4, PC1, PC2, perfil OMS)
=====================================================================================
Corre en CPU. Lee las salidas de EXP-002, 003, 003b, 004, 006 y 008. No entrena nada.
- IC 95 % por bootstrap (2000 remuestreos por imagen) para AP50, AUC, sensibilidad, especificidad y pointing game.
- Perfil OMS para tamizaje: sensibilidad ≥ 0,90 y especificidad ≥ 0,70.
- PC1: Wilcoxon pareado (IoU por imagen, YOLO vs mejor explicación). PC2: Mann-Whitney (IoU aciertos vs errores).
Salidas: resumen.json, tablas.md (listas para la tesis), roc_interno.png, roc_externo.png
"""
import glob, json, os
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve
from scipy.stats import wilcoxon, mannwhitneyu
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

W, B, rng = "/kaggle/working", 2000, np.random.default_rng(42)
def archivo(nombre, kernel):
    return [p for p in glob.glob(f"/kaggle/input/**/{nombre}", recursive=True) if kernel in p][0]
def leer_json(kernel): return json.load(open(archivo("resumen.json", kernel)))

splits = pd.read_csv(archivo("splits.csv", "particiones"))
r03, r03b, r04, r06, r08 = (leer_json(k) for k in ["yolo-baseline", "particion-ingenua", "clasificadores", "explicaciones", "prueba-externa"])
OMS = (0.90, 0.70)
def ic(v): return [round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)]

# ------------------------------------------------------------- AP50 con IC (YOLO, test interno)
test = splits[splits.particion == "test"].reset_index(drop=True)
pred = pd.read_csv(archivo("yolo_pred_test.csv", "explicaciones"))
def iou_caja(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy; u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0
tp_img = {}
for _, r in test.iterrows():
    gt = [(x, y, x + w, y + h) for x, y, w, h in json.loads(r.cajas)]
    p = pred[pred.fname == r.fname].sort_values("conf", ascending=False)
    usado, flags = set(), []
    for _, q in p.iterrows():
        cand = [(iou_caja((q.x0, q.y0, q.x1, q.y1), g), j) for j, g in enumerate(gt) if j not in usado]
        best = max(cand, default=(0, -1))
        if best[0] >= 0.5: usado.add(best[1]); flags.append((q.conf, 1))
        else: flags.append((q.conf, 0))
    tp_img[r.fname] = (np.array(flags).reshape(-1, 2), len(gt))
def ap50(nombres):
    f = np.concatenate([tp_img[n][0] for n in nombres]); npos = sum(tp_img[n][1] for n in nombres)
    if npos == 0 or len(f) == 0: return 0.0
    f = f[np.argsort(-f[:, 0])]; tp = np.cumsum(f[:, 1]); fp = np.cumsum(1 - f[:, 1])
    rec, prec = tp / npos, tp / np.maximum(tp + fp, 1e-9)
    prec = np.maximum.accumulate(prec[::-1])[::-1]
    return float(np.mean([prec[rec >= t].max() if (rec >= t).any() else 0 for t in np.linspace(0, 1, 101)]))
nombres = test.fname.to_numpy()
ap = ap50(nombres); ap_b = [ap50(rng.choice(nombres, len(nombres))) for _ in range(500)]
res = {"experimento": "EXP-009", "bootstrap": B,
       "CE2": {"AP50": round(ap, 4), "IC95": ic(ap_b), "AP50_ultralytics": r03["test_todas"]["AP50"],
               "cumple": ap >= 0.50, "nota": "AP50 recalculado (101 puntos, conf ≥ 0,01) para poder remuestrear"}}

# ------------------------------------------------------------- Decisión por imagen (interno y externo)
def binario(y, s, u):
    y, s = np.asarray(y), np.asarray(s); idx = np.arange(len(y))
    out = {"n": int(len(y)), "umbral": round(float(u), 4)}
    def m(i):
        yy, ss = y[i], s[i]; pr = ss >= u
        return roc_auc_score(yy, ss) if len(set(yy)) > 1 else np.nan, pr[yy == 1].mean(), (~pr[yy == 0]).mean()
    a, se, sp = m(idx); bs = np.array([m(rng.choice(idx, len(idx))) for _ in range(B)])
    out.update(AUC=round(a, 4), AUC_IC95=ic(bs[:, 0][~np.isnan(bs[:, 0])]), sensibilidad=round(se, 4),
               sens_IC95=ic(bs[:, 1]), especificidad=round(sp, 4), espec_IC95=ic(bs[:, 2]),
               cumple_OMS=bool(se >= OMS[0] and sp >= OMS[1]))
    return out
p03 = pd.read_csv(archivo("puntajes_test.csv", "yolo-baseline"))
interno = {"yolo": binario(p03.y, p03.puntaje, r03["imagen_test"]["umbral_elegido_en_val"])}
curvas = {"yolo": (p03.y, p03.puntaje)}
for tipo, v in r04["modelos"].items():
    d = pd.read_csv(archivo(f"prob_{tipo}_test.csv", "clasificadores"))
    interno[tipo] = binario((d.y == 2).astype(int), d.p_tb, v["umbral_tb_val"]); curvas[tipo] = ((d.y == 2).astype(int), d.p_tb)
res["CE3_interno"] = interno
ext = pd.read_csv(archivo("puntajes_externos.csv", "prueba-externa"))
res["CE3_externo"] = {f"{fu}:{mod}": binario(d.y, d[mod], u) for fu, d in [("Shenzhen", ext[ext.fuente == "Shenzhen"]),
                      ("Montgomery", ext[ext.fuente == "Montgomery"]), ("ambas", ext)] for mod, u in r08["umbrales"].items()}
res["externo_quitadas_casi_duplicado"] = r08["quitadas_casi_duplicado"]

# ------------------------------------------------------------- Fuga: partición por grupos vs ingenua
p03b = pd.read_csv(archivo("puntajes_test.csv", "particion-ingenua"))
res["fuga"] = {"grupos": {"AP50": r03["test_todas"]["AP50"], "AUC": r03["imagen_test"]["AUC"]},
               "ingenua": {"AP50": r03b["test_todas"]["AP50"], "AUC": r03b["imagen_test"]["AUC"], **r03b["fuga"]}}
if p03b.con_duplicado_en_train.sum() > 0 and p03b[p03b.con_duplicado_en_train == 1].y.nunique() > 1:
    res["fuga"]["ingenua"]["AUC_test_con_duplicado"] = round(float(roc_auc_score(*p03b[p03b.con_duplicado_en_train == 1][["y", "puntaje"]].T.values)), 4)

# ------------------------------------------------------------- Explicaciones: CE4, PC1, PC2
xai = pd.read_csv(archivo("xai_por_imagen.csv", "explicaciones"))
pg = {}
for fu, d in xai.groupby("fuente"):
    v = d.pointing.to_numpy(); bs = [rng.choice(v, len(v)).mean() for _ in range(B)]
    pg[fu] = {"pointing": round(v.mean(), 4), "IC95": ic(bs), "iou": round(d.iou.mean(), 4),
              "energia": None if d.energia.isna().all() else round(d.energia.mean(), 4), "n": int(len(d))}
res["CE4"] = pg
cams = {k: v for k, v in pg.items() if k != "yolo"}
mejor = max(cams, key=lambda k: cams[k]["pointing"])
res["CE4_cumple"] = cams[mejor]["pointing"] >= 0.70; res["mejor_explicacion"] = mejor
a = xai[xai.fuente == "yolo"].set_index("fname").iou; b = xai[xai.fuente == mejor].set_index("fname").iou
a, b = a.align(b, join="inner")
st = wilcoxon(a, b) if (a != b).any() else None
res["PC1"] = {"iou_yolo": round(a.mean(), 4), "iou_mejor_explicacion": round(b.mean(), 4), "n": int(len(a)),
              "wilcoxon_p": None if st is None else float(st.pvalue)}
d = xai[xai.fuente == mejor]
ok, mal = d[d.pred == 2].iou, d[d.pred != 2].iou
res["PC2"] = {"iou_aciertos": round(ok.mean(), 4) if len(ok) else None, "iou_errores": round(mal.mean(), 4) if len(mal) else None,
              "n_aciertos": int(len(ok)), "n_errores": int(len(mal)),
              "mannwhitney_p": float(mannwhitneyu(ok, mal).pvalue) if len(ok) and len(mal) else None}

# ------------------------------------------------------------- Figuras y tablas
for nombre, cur in [("roc_interno", curvas), ("roc_externo", {m: (ext.y, ext[m]) for m in r08["umbrales"]})]:
    plt.figure(figsize=(5, 5))
    for k, (y, s) in cur.items():
        fpr, tpr, _ = roc_curve(y, s); plt.plot(fpr, tpr, label=f"{k} (AUC {roc_auc_score(y, s):.3f})")
    plt.plot([0, 1], [0, 1], "k:", lw=1); plt.axhline(OMS[0], color="gray", ls="--", lw=0.8); plt.axvline(1 - OMS[1], color="gray", ls="--", lw=0.8)
    plt.xlabel("1 − especificidad"); plt.ylabel("Sensibilidad"); plt.legend(fontsize=8); plt.tight_layout()
    plt.savefig(os.path.join(W, f"{nombre}.png"), dpi=130); plt.close()

f = lambda v, c: f"{v:.3f} [{c[0]:.3f}–{c[1]:.3f}]"
L = ["## Tabla A. Detección de lesiones (test interno)", "", "| Modelo | AP50 [IC 95 %] | ¿CE2 (≥ 0,50)? |", "|---|---|---|",
     f"| YOLO11s | {f(res['CE2']['AP50'], res['CE2']['IC95'])} | {'Sí' if res['CE2']['cumple'] else 'No'} |", "",
     "## Tabla B. Tamizaje por imagen: TB sí o no", "", "| Conjunto | Modelo | n | AUC [IC 95 %] | Sensibilidad [IC 95 %] | Especificidad [IC 95 %] | ¿Perfil OMS? |",
     "|---|---|---|---|---|---|---|"]
for conj, dd in [("Interno", {f"{k}": v for k, v in interno.items()}), ("Externo", res["CE3_externo"])]:
    for k, v in dd.items():
        L.append(f"| {conj} | {k} | {v['n']} | {f(v['AUC'], v['AUC_IC95'])} | {f(v['sensibilidad'], v['sens_IC95'])} | {f(v['especificidad'], v['espec_IC95'])} | {'Sí' if v['cumple_OMS'] else 'No'} |")
L += ["", "## Tabla C. Explicaciones frente a las cajas de los radiólogos", "", "| Fuente | n | Pointing game [IC 95 %] | IoU | Energía en caja |", "|---|---|---|---|---|"]
for k, v in sorted(pg.items(), key=lambda t: -t[1]["pointing"]):
    L.append(f"| {k} | {v['n']} | {f(v['pointing'], v['IC95'])} | {v['iou']:.3f} | {'—' if v['energia'] is None else round(v['energia'], 3)} |")
L += ["", f"PC1 (Wilcoxon, IoU YOLO {res['PC1']['iou_yolo']} vs {mejor} {res['PC1']['iou_mejor_explicacion']}): p = {res['PC1']['wilcoxon_p']}",
      f"PC2 (Mann-Whitney, IoU aciertos {res['PC2']['iou_aciertos']} vs errores {res['PC2']['iou_errores']}): p = {res['PC2']['mannwhitney_p']}",
      "", "## Tabla D. Efecto de la fuga (EXP-003 vs EXP-003b)", "", "| Partición | AP50 | AUC | Test con duplicado en train |", "|---|---|---|---|",
      f"| Por grupos (sin fuga) | {res['fuga']['grupos']['AP50']} | {res['fuga']['grupos']['AUC']} | 0 |",
      f"| Ingenua (por imagen) | {res['fuga']['ingenua']['AP50']} | {res['fuga']['ingenua']['AUC']} | {res['fuga']['ingenua']['test_con_duplicado_en_train']} |"]
open(os.path.join(W, "tablas.md"), "w", encoding="utf-8").write("\n".join(L))
json.dump(res, open(os.path.join(W, "resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2, default=float)
print("\n".join(L))
