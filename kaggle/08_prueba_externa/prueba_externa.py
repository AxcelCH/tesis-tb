"""
EXP-008 · Prueba externa en Shenzhen y Montgomery (OE3 / CE3, D-023)
====================================================================
Corre en GPU. Entradas: detector YOLO (EXP-003), clasificadores (EXP-004), TBX11K y los datos NLM
(kmader/pulmonary-chest-xray-abnormalities).

1. Quita las imágenes externas casi duplicadas de cualquier imagen etiquetada de TBX11K (dHash 256 bits, Hamming ≤ 8).
2. Puntaje de TB por imagen: YOLO = confianza máxima de sus cajas; clasificadores = probabilidad de la clase TB.
3. Sensibilidad y especificidad con el umbral elegido en la validación interna (sin reajustar), y AUC.
Salidas: puntajes_externos.csv, resumen.json
"""
import glob, json, os, subprocess, sys, time
T0 = time.time()
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "ultralytics", "torchxrayvision", "timm"], check=True)

import numpy as np, pandas as pd, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image
from sklearn.metrics import roc_auc_score
import torchxrayvision as xrv, timm
from ultralytics import YOLO

W, DEV, IMG, TAM = "/kaggle/working", "cuda", 384, 512
buscar = lambda pat: glob.glob(f"/kaggle/input/**/{pat}", recursive=True)
r03 = json.load(open([p for p in buscar("resumen.json") if "yolo-baseline" in p][0]))
r04 = json.load(open([p for p in buscar("resumen.json") if "clasificadores" in p][0]))
DIR_TBX = os.path.dirname(buscar("tbx11k-simplified/images/*.png")[0])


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


def dhash(ruta):
    with Image.open(ruta) as im:
        a = np.asarray(im.convert("L").resize((17, 16), Image.Resampling.LANCZOS), dtype=np.int16)
    return np.packbits((a[:, 1:] > a[:, :-1]).flatten())

# ------------------------------------------------------------- 1. Externos y deduplicación
ext = [p for p in buscar("*.png") if ("montgomery" in p.lower() or "chinaset" in p.lower()) and "mask" not in p.lower()]
df = pd.DataFrame({"ruta": ext})
df["fuente"] = np.where(df.ruta.str.lower().str.contains("montgomery"), "Montgomery", "Shenzhen")
df["y"] = df.ruta.map(lambda p: int(os.path.splitext(p)[0][-1]))
H_ext = np.stack([dhash(p) for p in df.ruta])
tbx = sorted(glob.glob(os.path.join(DIR_TBX, "*.png")))
H_tbx = np.stack([dhash(p) for p in tbx])
popc = np.unpackbits(np.arange(256, dtype=np.uint8)[:, None], axis=1).sum(1)
dmin = np.array([popc[np.bitwise_xor(H_tbx, h)].sum(1).min() for h in H_ext])
df["dist_min_tbx"] = dmin
quitadas = df[dmin <= 8]
df = df[dmin > 8].reset_index(drop=True)
print("Externas:", len(ext), "quitadas por casi duplicado:", len(quitadas), flush=True)

# ------------------------------------------------------------- 2. Puntajes
yolo = YOLO([p for p in buscar("best.pt") if "yolo-baseline" in p][0])
s = []
for i in range(0, len(df), 32):
    for r in yolo.predict(df.ruta[i:i + 32].tolist(), imgsz=TAM, conf=0.001, device=0, verbose=False):
        s.append(float(r.boxes.conf.max()) if len(r.boxes) else 0.0)
df["yolo"] = s

DIAG = []
def tensor(ruta):
    """Carga robusta: respeta 16 bits y RGB (convert("L") satura las imágenes de 16 bits)."""
    with Image.open(ruta) as im:
        modo = im.mode; a = np.asarray(im).astype(np.float32)
    if a.ndim == 3:
        a = a[..., :3].mean(-1)
    a = a / (65535.0 if a.max() > 255 else 255.0)
    DIAG.append({"modo": modo, "media": float(a.mean()), "max": float(a.max())})
    im = Image.fromarray(a, mode="F").resize((IMG, IMG), Image.BILINEAR)
    return torch.from_numpy(np.clip(np.asarray(im, dtype=np.float32), 0, 1))[None]

X = torch.stack([tensor(p) for p in df.ruta])
diag = pd.DataFrame(DIAG); diag["fuente"] = df.fuente.values
res_diag = {f: {"modos": d.modo.value_counts().to_dict(), "media": round(d.media.mean(), 3), "max": round(d["max"].mean(), 3)}
            for f, d in diag.groupby("fuente")}
for tipo in r04["modelos"]:
    m = Clf(tipo).to(DEV).eval()
    m.load_state_dict(torch.load(buscar(f"clf_{tipo}.pt")[0], map_location=DEV))
    P = []
    with torch.no_grad():
        for i in range(0, len(X), 32):
            P.append(F.softmax(m(X[i:i + 32].to(DEV)), 1)[:, 2].cpu())
    df[tipo] = torch.cat(P).numpy()

# ------------------------------------------------------------- 2b. Control: mismo cargador sobre el test interno de TBX11K
control = {}
pt = pd.read_csv(buscar("prob_effnet_b0_test.csv")[0])
Xc = torch.stack([tensor(os.path.join(DIR_TBX, f)) for f in pt.fname]); DIAG.clear()
for tipo in r04["modelos"]:
    m = Clf(tipo).to(DEV).eval(); m.load_state_dict(torch.load(buscar(f"clf_{tipo}.pt")[0], map_location=DEV))
    with torch.no_grad():
        pc = torch.cat([F.softmax(m(Xc[i:i + 32].to(DEV)), 1)[:, 2].cpu() for i in range(0, len(Xc), 32)]).numpy()
    control[tipo] = round(float(roc_auc_score((pt.y == 2).astype(int), pc)), 4)
print("Control interno (AUC TB con el mismo cargador):", control, flush=True)

# ------------------------------------------------------------- 3. Métricas con el umbral de validación interna
UMB = {"yolo": r03["imagen_test"]["umbral_elegido_en_val"], **{k: v["umbral_tb_val"] for k, v in r04["modelos"].items()}}
res = {"experimento": "EXP-008", "version": 2, "diagnostico_carga": res_diag, "externas_total": len(ext), "quitadas_casi_duplicado": int(len(quitadas)),
       "quitadas_por_fuente": quitadas.fuente.value_counts().to_dict(),
       "evaluadas": {f"{f}:{'tb' if y else 'normal'}": int(n) for (f, y), n in df.groupby(["fuente", "y"]).size().items()},
       "umbrales": UMB, "control_auc_tbx_test": control, "metricas": {}}
for sub, d in [("Shenzhen", df[df.fuente == "Shenzhen"]), ("Montgomery", df[df.fuente == "Montgomery"]), ("ambas", df)]:
    for mod, u in UMB.items():
        pred = d[mod] >= u
        res["metricas"][f"{sub}:{mod}"] = {
            "AUC": round(float(roc_auc_score(d.y, d[mod])), 4),
            "sensibilidad": round(float(pred[d.y == 1].mean()), 4),
            "especificidad": round(float((~pred[d.y == 0]).mean()), 4), "n": int(len(d))}
df.drop(columns="ruta").assign(archivo=df.ruta.map(os.path.basename)).to_csv(os.path.join(W, "puntajes_externos.csv"), index=False)
res["tiempo_min"] = round((time.time() - T0) / 60, 1)
json.dump(res, open(os.path.join(W, "resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
