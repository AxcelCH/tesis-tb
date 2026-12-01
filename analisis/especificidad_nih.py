"""EXP-011b · Falsos positivos de TB en NIH ChestX-ray14 (radiografías sin TB conocida).
Usa los puntajes de EXP-011 y dos umbrales: (a) el fijado en la validación interna;
(b) el recalibrado con 100 radiografías externas (50 TB / 50 normales, meta de sensibilidad 0.93),
repetido 500 veces como en EXP-010. Salida: resultados/11_especificidad_nih/especificidad.json"""
import json
import numpy as np, pandas as pd

def proportion_confint(k, n, method="wilson", z=1.959964):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h

rng = np.random.default_rng(42)
nih = pd.read_csv("resultados/11_especificidad_nih/puntajes_nih.csv")
ext = pd.read_csv("resultados/08_prueba_externa/puntajes_externos.csv")
uval = json.load(open("resultados/11_especificidad_nih/resumen.json"))["umbrales_val"]
GR = {"sin_hallazgos": nih.grupo == "sin_hallazgos", "hallazgos_similares": nih.grupo == "hallazgos_similares", "todas": nih.grupo.notna()}

def umbral_sens(y, s, meta):
    pos = np.sort(s[y == 1])[::-1]
    return pos[int(np.ceil(meta * len(pos))) - 1]

out = {"experimento": "EXP-011b", "umbral_validacion": {}, "umbral_recalibrado_n100_meta0.93": {}}
for m in ["yolo", "densenet_xrv", "effnet_b0"]:
    for g, msk in GR.items():
        k = int((nih.loc[msk, m] >= uval[m]).sum()); n = int(msk.sum())
        lo, hi = proportion_confint(k, n, method="wilson")
        out["umbral_validacion"][f"{g}:{m}"] = {"especificidad": round(1 - k / n, 3), "IC95": [round(1 - hi, 3), round(1 - lo, 3)], "n": n}
    y, s = ext.y.to_numpy(), ext[m].to_numpy()
    ip, ineg = np.where(y == 1)[0], np.where(y == 0)[0]
    us = [umbral_sens(y[c], s[c], 0.93) for c in (np.concatenate([rng.choice(ip, 50, replace=False), rng.choice(ineg, 50, replace=False)]) for _ in range(500))]
    for g, msk in GR.items():
        sp = [float((nih.loc[msk, m] < u).mean()) for u in us]
        out["umbral_recalibrado_n100_meta0.93"][f"{g}:{m}"] = {"especificidad": [round(float(np.percentile(sp, p)), 3) for p in (50, 2.5, 97.5)], "umbral_mediano": round(float(np.median(us)), 4)}
json.dump(out, open("resultados/11_especificidad_nih/especificidad.json", "w"), indent=2, ensure_ascii=False)
print(json.dumps(out, indent=1))
