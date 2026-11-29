"""
EXP-007 · Variante YOLO11m (mismo protocolo que EXP-003) (OE2 / CE2: AP50 ≥ 0.50 en lesiones TB)
========================================================================
Corre en GPU (T4). Usa las particiones de EXP-002 (kernel tesis-tb-02-particiones).

  1. Arma el dataset en formato YOLO con enlaces simbólicos (no copia imágenes):
     una clase ("tb"); las imágenes sanas y de enfermos sin TB entran como fondo
     (archivo de etiquetas vacío), así el detector aprende a no marcar falsos positivos.
  2. Entrena YOLO11s preentrenado en COCO (transferencia de aprendizaje).
  3. Evalúa en test:  AP50 con todas las imágenes (CE2) y solo con imágenes TB (comparable con Liu et al.).
  4. Decisión por imagen: puntaje = confianza máxima de las cajas → AUC, y sensibilidad/especificidad
     con un umbral elegido en val para sensibilidad ≥ 0.90 (insumo para comparar con el clasificador).
  5. Guarda resumen.json + curvas en /kaggle/working.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time

T0 = time.time()
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "ultralytics"], check=True)

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from ultralytics import YOLO

CFG = dict(modelo="yolo11m.pt", imgsz=512, epochs=80, patience=20, batch=16, seed=42)
W = "/kaggle/working"
D = os.path.join(W, "yolo")

splits = pd.read_csv(glob.glob("/kaggle/input/**/splits.csv", recursive=True)[0])
dir_img = os.path.dirname(glob.glob("/kaggle/input/**/tbx11k-simplified/images/*.png", recursive=True)[0])
TAM = 512.0

# ------------------------------------------------------------- 1. Dataset YOLO
listas = {}
for part in ["train", "val", "test"]:
    os.makedirs(f"{D}/images/{part}", exist_ok=True)
    os.makedirs(f"{D}/labels/{part}", exist_ok=True)
    rutas = []
    for _, r in splits[splits.particion == part].iterrows():
        dst = f"{D}/images/{part}/{r.fname}"
        if not os.path.exists(dst):
            os.symlink(os.path.join(dir_img, r.fname), dst)
        lineas = []
        for x, y, w, h in json.loads(r.cajas):
            x0, y0 = max(0.0, x), max(0.0, y)
            x1, y1 = min(TAM, x + w), min(TAM, y + h)
            if x1 > x0 and y1 > y0:
                lineas.append(f"0 {(x0 + x1) / 2 / TAM:.6f} {(y0 + y1) / 2 / TAM:.6f} "
                              f"{(x1 - x0) / TAM:.6f} {(y1 - y0) / TAM:.6f}")
        with open(f"{D}/labels/{part}/{os.path.splitext(r.fname)[0]}.txt", "w") as f:
            f.write("\n".join(lineas))
        rutas.append(dst)
    listas[part] = rutas

# lista auxiliar: solo imágenes TB del test
tb_test = [f"{D}/images/test/{f}" for f in splits[(splits.particion == "test") & (splits.clase == "tb")].fname]
with open(f"{D}/test_tb.txt", "w") as f:
    f.write("\n".join(tb_test))

def yaml(nombre, val):
    p = f"{D}/{nombre}.yaml"
    with open(p, "w") as f:
        f.write(f"path: {D}\ntrain: images/train\nval: {val}\nnames:\n  0: tb\n")
    return p

data_yaml = yaml("data", "images/val")
test_yaml = yaml("data_test", "images/test")
test_tb_yaml = yaml("data_test_tb", "test_tb.txt")

# ------------------------------------------------------------- 2. Entrenamiento
model = YOLO(CFG["modelo"])
model.train(data=data_yaml, imgsz=CFG["imgsz"], epochs=CFG["epochs"], patience=CFG["patience"],
            batch=CFG["batch"], seed=CFG["seed"], deterministic=True, device=0, workers=4,
            project=W, name="run", exist_ok=True, plots=True, verbose=False)
best = os.path.join(W, "run", "weights", "best.pt")
model = YOLO(best)

# ------------------------------------------------------------- 3. Evaluación por lesión
def metricas(yaml_path, nombre):
    m = model.val(data=yaml_path, split="val", imgsz=CFG["imgsz"], batch=CFG["batch"], device=0,
                  project=W, name=f"eval_{nombre}", exist_ok=True, plots=True, verbose=False)
    return {"AP50": round(float(m.box.map50), 4), "AP50_95": round(float(m.box.map), 4),
            "precision": round(float(m.box.mp), 4), "recall": round(float(m.box.mr), 4)}

res = {"experimento": "EXP-007", "config": CFG,
       "imagenes": {p: len(v) for p, v in listas.items()},
       "cajas": splits.groupby("particion")["n_cajas"].sum().astype(int).to_dict()}
res["val"] = metricas(data_yaml, "val")
res["test_todas"] = metricas(test_yaml, "test")
res["test_solo_tb"] = metricas(test_tb_yaml, "test_tb")
res["CE2_cumple"] = res["test_todas"]["AP50"] >= 0.50

# ------------------------------------------------------------- 4. Decisión por imagen
def puntajes(rutas):
    out = []
    for i in range(0, len(rutas), 64):
        for p in model.predict(rutas[i:i + 64], imgsz=CFG["imgsz"], conf=0.001, device=0, verbose=False):
            out.append(float(p.boxes.conf.max()) if len(p.boxes) else 0.0)
    return np.array(out)

def etiquetas(part):
    s = splits[splits.particion == part]
    return (s.clase == "tb").to_numpy().astype(int)

s_val, y_val = puntajes(listas["val"]), etiquetas("val")
s_test, y_test = puntajes(listas["test"]), etiquetas("test")
umbrales = np.unique(s_val)[::-1]
umbral = next((u for u in umbrales if (s_val[y_val == 1] >= u).mean() >= 0.90), umbrales[-1])
pred = s_test >= umbral
res["imagen_test"] = {
    "AUC": round(float(roc_auc_score(y_test, s_test)), 4),
    "umbral_elegido_en_val": round(float(umbral), 4),
    "sensibilidad": round(float(pred[y_test == 1].mean()), 4),
    "especificidad": round(float((~pred[y_test == 0]).mean()), 4),
}
pd.DataFrame({"fname": splits[splits.particion == "test"].fname, "y": y_test, "puntaje": s_test}) \
  .to_csv(os.path.join(W, "puntajes_test.csv"), index=False)

# ------------------------------------------------------------- 5. Salidas livianas
for f in ["results.csv", "results.png", "BoxPR_curve.png", "PR_curve.png", "confusion_matrix.png"]:
    src = os.path.join(W, "run", f)
    if os.path.exists(src):
        shutil.copy(src, os.path.join(W, f))
for f in ["BoxPR_curve.png", "PR_curve.png"]:
    src = os.path.join(W, "eval_test", f)
    if os.path.exists(src):
        shutil.copy(src, os.path.join(W, "test_" + f))
shutil.rmtree(D, ignore_errors=True)          # quitar enlaces y etiquetas temporales de la salida
res["tiempo_min"] = round((time.time() - T0) / 60, 1)
with open(os.path.join(W, "resumen.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
