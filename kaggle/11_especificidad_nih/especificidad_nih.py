"""
EXP-011 · Especificidad externa frente a otras enfermedades (NIH ChestX-ray14)
=============================================================================
NIH ChestX-ray14 no tiene etiqueta de TB: se usa solo para medir FALSOS POSITIVOS en una población de EE. UU.
Muestra (semilla 42, una imagen por paciente, vista PA):
  - 1000 "No Finding"
  - 1000 con hallazgos que pueden parecerse a TB: Consolidation, Infiltration, Fibrosis, Nodule, Mass, Pleural_Thickening
Puntajes: YOLO (confianza máxima) y clasificadores (probabilidad de TB); tasa de "positivo TB" con el umbral de validación.
Salidas: puntajes_nih.csv, resumen.json. (El umbral recalibrado se aplica después, en CPU, sobre puntajes_nih.csv.)
Limitación: las etiquetas de NIH se extrajeron de informes con PLN y no descartan TB con certeza.
"""
import glob, json, os, subprocess, sys, time
T0 = time.time()
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "ultralytics", "torchxrayvision", "timm"], check=True)

import numpy as np, pandas as pd, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image
import torchxrayvision as xrv, timm
from ultralytics import YOLO

W, DEV, IMG, TAM, N = "/kaggle/working", "cuda", 384, 512, 1000
buscar = lambda pat: glob.glob(f"/kaggle/input/**/{pat}", recursive=True)
r03 = json.load(open([p for p in buscar("resumen.json") if "yolo-baseline" in p][0]))
r04 = json.load(open([p for p in buscar("resumen.json") if "clasificadores" in p][0]))
SIMIL = ["Consolidation", "Infiltration", "Fibrosis", "Nodule", "Mass", "Pleural_Thickening"]

# ------------------------------------------------------------- Muestra
meta = pd.read_csv(buscar("Data_Entry_2017*.csv")[0])
rutas = {os.path.basename(p): p for p in buscar("images*/images/*.png")}
meta = meta[(meta["View Position"] == "PA") & meta["Image Index"].isin(rutas)]
meta = meta.sample(frac=1, random_state=42).drop_duplicates("Patient ID")
sano = meta[meta["Finding Labels"] == "No Finding"].head(N).assign(grupo="sin_hallazgos")
simil = meta[meta["Finding Labels"].str.split("|").map(lambda l: any(x in SIMIL for x in l))].head(N).assign(grupo="hallazgos_similares")
df = pd.concat([sano, simil]).reset_index(drop=True)
df["ruta"] = df["Image Index"].map(rutas)
print(df.grupo.value_counts().to_dict(), flush=True)


class Clf(nn.Module):
    def __init__(self, tipo):
        super().__init__()
        self.tipo = tipo
        if tipo == "densenet_xrv":
            self.body = xrv.models.DenseNet(weights="densenet121-res224-all").features; nf = 1024
        else:
            self.body = timm.create_model("efficientnet_b0", pretrained=False, num_classes=0, global_pool=""); nf = self.body.num_features
        self.head = nn.Linear(nf, 3)
        self.register_buffer("mean", torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1))
    def forward(self, x):
        x = x * 2048 - 1024 if self.tipo == "densenet_xrv" else (x.repeat(1, 3, 1, 1) - self.mean) / self.std
        return self.head(F.adaptive_avg_pool2d(F.relu(self.body(x)), 1).flatten(1))


def tensor(ruta):
    with Image.open(ruta) as im:
        a = np.asarray(im).astype(np.float32)
    if a.ndim == 3:
        a = a[..., :3].mean(-1)
    a = a / (65535.0 if a.max() > 255 else 255.0)
    im = Image.fromarray(a, mode="F").resize((IMG, IMG), Image.BILINEAR)
    return torch.from_numpy(np.clip(np.asarray(im, dtype=np.float32), 0, 1))[None]

# ------------------------------------------------------------- Puntajes
yolo = YOLO([p for p in buscar("best.pt") if "yolo-baseline" in p][0])
s = []
for i in range(0, len(df), 32):
    for r in yolo.predict(df.ruta[i:i + 32].tolist(), imgsz=TAM, conf=0.001, device=0, verbose=False):
        s.append(float(r.boxes.conf.max()) if len(r.boxes) else 0.0)
df["yolo"] = s
X = torch.stack([tensor(p) for p in df.ruta])
for tipo in r04["modelos"]:
    m = Clf(tipo).to(DEV).eval(); m.load_state_dict(torch.load(buscar(f"clf_{tipo}.pt")[0], map_location=DEV))
    with torch.no_grad():
        df[tipo] = torch.cat([F.softmax(m(X[i:i + 32].to(DEV)), 1)[:, 2].cpu() for i in range(0, len(X), 32)]).numpy()

UMB = {"yolo": r03["imagen_test"]["umbral_elegido_en_val"], **{k: v["umbral_tb_val"] for k, v in r04["modelos"].items()}}
res = {"experimento": "EXP-011", "n": df.grupo.value_counts().to_dict(), "umbrales_val": UMB, "tasa_positivos_TB": {}}
for g, d in [("sin_hallazgos", df[df.grupo == "sin_hallazgos"]), ("hallazgos_similares", df[df.grupo == "hallazgos_similares"]), ("todas", df)]:
    for mod, u in UMB.items():
        res["tasa_positivos_TB"][f"{g}:{mod}"] = round(float((d[mod] >= u).mean()), 4)
for h in SIMIL:
    d = df[df["Finding Labels"].str.contains(h)]
    res["tasa_positivos_TB"][f"{h}:yolo"] = round(float((d.yolo >= UMB["yolo"]).mean()), 4)
df[["Image Index", "Finding Labels", "grupo", "yolo", *r04["modelos"]]].to_csv(os.path.join(W, "puntajes_nih.csv"), index=False)
res["tiempo_min"] = round((time.time() - T0) / 60, 1)
json.dump(res, open(os.path.join(W, "resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
