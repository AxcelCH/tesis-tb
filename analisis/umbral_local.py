"""
EXP-010 · Recalibración local del umbral y combinación detector + clasificador (CPU, sin entrenar)
================================================================================================
Pregunta: si un establecimiento etiqueta una pequeña muestra local (n = 50 o 100 radiografías), ¿cuánto
mejora el tamizaje al recalibrar el umbral con esa muestra? ¿Ayuda combinar YOLO con el clasificador?

Protocolo (por fuente externa y en ambas juntas):
  1. Se toma al azar una muestra de calibración estratificada (mitad TB, mitad normal) de tamaño n.
  2. En ella se elige el menor umbral que da sensibilidad ≥ meta (0.90, y 0.93 como margen de seguridad).
  3. Se evalúa sensibilidad y especificidad en el resto de imágenes (que no se usaron para calibrar).
  4. Se repite 500 veces; se reporta la mediana y el intervalo 2.5–97.5 %.
Combinación: promedio de rangos percentiles de YOLO y del clasificador (no requiere escalas comparables).
Entradas: resultados/08_prueba_externa/puntajes_externos.csv. Salidas: resultados/10_umbral_local/
"""
import json, os
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score

rng = np.random.default_rng(42)
OUT = "resultados/10_umbral_local"; os.makedirs(OUT, exist_ok=True)
ext = pd.read_csv("resultados/08_prueba_externa/puntajes_externos.csv")
r08 = json.load(open("resultados/08_prueba_externa/resumen.json"))
rango = lambda s: s.rank(pct=True)
ext["yolo+densenet"] = (rango(ext.yolo) + rango(ext.densenet_xrv)) / 2
ext["yolo+effnet"] = (rango(ext.yolo) + rango(ext.effnet_b0)) / 2
MODELOS = ["yolo", "densenet_xrv", "effnet_b0", "yolo+densenet", "yolo+effnet"]

def umbral_sens(y, s, meta=0.90):
    pos = np.sort(s[y == 1])[::-1]
    return pos[int(np.ceil(meta * len(pos))) - 1]

def recalibrar(d, modelo, n, reps=500, meta=0.90):
    y, s = d.y.to_numpy(), d[modelo].to_numpy()
    i_pos, i_neg = np.where(y == 1)[0], np.where(y == 0)[0]
    se, sp = [], []
    for _ in range(reps):
        cal = np.concatenate([rng.choice(i_pos, n // 2, replace=False), rng.choice(i_neg, n // 2, replace=False)])
        resto = np.setdiff1d(np.arange(len(y)), cal)
        u = umbral_sens(y[cal], s[cal], meta)
        pr = s[resto] >= u
        se.append(pr[y[resto] == 1].mean()); sp.append((~pr[y[resto] == 0]).mean())
    q = lambda v: [round(float(np.percentile(v, p)), 3) for p in (50, 2.5, 97.5)]
    return {"sensibilidad": q(se), "especificidad": q(sp),
            "cumple_OMS_mediana": bool(np.median(se) >= 0.90 and np.median(sp) >= 0.70)}

res = {"experimento": "EXP-010", "repeticiones": 500, "resultados": {}}
filas = []
for fuente, d in [("ambas", ext), ("Shenzhen", ext[ext.fuente == "Shenzhen"]), ("Montgomery", ext[ext.fuente == "Montgomery"])]:
    for m in MODELOS:
        auc = round(float(roc_auc_score(d.y, d[m])), 4)
        sin = None
        if m in r08["umbrales"]:
            pr = d[m] >= r08["umbrales"][m]
            sin = [round(float(pr[d.y == 1].mean()), 3), round(float((~pr[d.y == 0]).mean()), 3)]
        for n in ([50, 100] if fuente != "Montgomery" else [50]):
          for meta in (0.90, 0.93):
            r = recalibrar(d, m, n, meta=meta)
            res["resultados"][f"{fuente}:{m}:n{n}:meta{meta}"] = {"AUC": auc, "umbral_interno_sens_espec": sin, **r}
            filas.append({"fuente": fuente, "modelo": m, "n_calibracion": n, "meta_sens_calibracion": meta, "AUC": auc,
                          "sens_umbral_interno": sin[0] if sin else None, "espec_umbral_interno": sin[1] if sin else None,
                          "sens_recalibrada": r["sensibilidad"][0], "sens_IC": f"{r['sensibilidad'][1]}–{r['sensibilidad'][2]}",
                          "espec_recalibrada": r["especificidad"][0], "espec_IC": f"{r['especificidad'][1]}–{r['especificidad'][2]}",
                          "cumple_OMS": r["cumple_OMS_mediana"]})
tab = pd.DataFrame(filas)
tab.to_csv(f"{OUT}/recalibracion.csv", index=False)
json.dump(res, open(f"{OUT}/resumen.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(tab.to_string(index=False))
