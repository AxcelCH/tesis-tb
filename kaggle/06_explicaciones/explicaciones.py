"""
EXP-006 · Explicaciones visuales medidas contra las cajas de los radiólogos (OE4 / CE4, PC1, PC2)
=================================================================================================
Corre en GPU. Entradas: particiones (EXP-002), detector YOLO (EXP-003) y clasificadores (EXP-004).

1. Para cada clasificador y cada método (Grad-CAM, Grad-CAM++, EigenCAM), en las imágenes de TB del test
   que tienen cajas: pointing game, energía dentro de las cajas e IoU (mapa binarizado al 50 % de su máximo).
2. YOLO en esas mismas imágenes: IoU de sus cajas (conf ≥ umbral de EXP-003) y pointing de la caja más confiable.
3. Predicciones de YOLO en TODO el test (para el AP50 con intervalo de confianza en la evaluación final).
4. Figuras de ejemplo: radiografía + cajas reales (verde) + cajas YOLO (rojo) + mapa de calor.
Salidas: xai_por_imagen.csv, yolo_pred_test.csv, resumen.json, ejemplos_*.png
"""
import glob, json, os, subprocess, sys, time
T0 = time.time()
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "ultralytics", "grad-cam", "torchxrayvision", "timm"], check=True)

import numpy as np, pandas as pd, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image
import torchxrayvision as xrv, timm
from ultralytics import YOLO
from pytorch_grad_cam import GradCAM, GradCAMPlusPlus, EigenCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

W, DEV, IMG, TAM = "/kaggle/working", "cuda", 384, 512
buscar = lambda pat: glob.glob(f"/kaggle/input/**/{pat}", recursive=True)
splits = pd.read_csv(buscar("splits.csv")[0])
DIR = os.path.dirname(buscar("tbx11k-simplified/images/*.png")[0])
r03 = json.load(open([p for p in buscar("resumen.json") if "yolo-baseline" in p][0]))
r04 = json.load(open([p for p in buscar("resumen.json") if "clasificadores" in p][0]))
UMB_YOLO = r03["imagen_test"]["umbral_elegido_en_val"]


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
    def capa_cam(self):
        return self.body.norm5 if self.tipo == "densenet_xrv" else self.body.bn2
    def forward(self, x):
        x = x * 2048 - 1024 if self.tipo == "densenet_xrv" else (x.repeat(1, 3, 1, 1) - self.mean) / self.std
        return self.head(F.adaptive_avg_pool2d(F.relu(self.body(x)), 1).flatten(1))


def cargar(f, tam):
    im = Image.open(os.path.join(DIR, f)).convert("L").resize((tam, tam), Image.BILINEAR)
    return np.asarray(im, dtype=np.float32) / 255.0

def mascara(cajas, escala=1.0):
    m = np.zeros((TAM, TAM), bool)
    for x0, y0, x1, y1 in cajas:
        m[max(0, int(y0)):int(np.ceil(y1)), max(0, int(x0)):int(np.ceil(x1))] = True
    return m

def gt_cajas(fila):
    return [(x, y, x + w, y + h) for x, y, w, h in json.loads(fila.cajas)]

def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 0.0

test = splits[splits.particion == "test"].reset_index(drop=True)
tb = test[test.n_cajas > 0].reset_index(drop=True)
filas, ejemplos = [], {}

# ------------------------------------------------------------- 1. Explicaciones de los clasificadores
METODOS = {"gradcam": GradCAM, "gradcampp": GradCAMPlusPlus, "eigencam": EigenCAM}
for tipo in r04["modelos"]:
    m = Clf(tipo).to(DEV).eval()
    pesos = [p for p in buscar(f"clf_{tipo}.pt")][0]
    m.load_state_dict(torch.load(pesos, map_location=DEV))
    for _, r in tb.iterrows():
        x = torch.from_numpy(cargar(r.fname, IMG))[None, None].to(DEV)
        with torch.no_grad():
            p = F.softmax(m(x), 1)[0].cpu().numpy()
        gt = mascara(gt_cajas(r))
        for nombre, Met in METODOS.items():
            with Met(model=m, target_layers=[m.capa_cam()]) as cam:
                h = cam(input_tensor=x, targets=[ClassifierOutputTarget(2)])[0]
            h = np.asarray(Image.fromarray(h.astype(np.float32)).resize((TAM, TAM), Image.BILINEAR))
            h = np.clip(h, 0, None)
            yx = np.unravel_index(h.argmax(), h.shape)
            filas.append({"fname": r.fname, "fuente": f"{tipo}:{nombre}", "p_tb": float(p[2]), "pred": int(p.argmax()),
                          "pointing": int(gt[yx]), "energia": float(h[gt].sum() / max(h.sum(), 1e-8)),
                          "iou": iou(h >= 0.5 * h.max(), gt)})
            if len(ejemplos) < 6 and tipo == r04["mejor_modelo"] and nombre == "gradcam":
                ejemplos[r.fname] = {"cam": h}
    del m; torch.cuda.empty_cache()

# ------------------------------------------------------------- 2-3. YOLO
yolo = YOLO([p for p in buscar("best.pt") if "yolo-baseline" in p][0])
pred_rows = []
rutas = [os.path.join(DIR, f) for f in test.fname]
for i in range(0, len(rutas), 64):
    for f, res in zip(test.fname[i:i + 64], yolo.predict(rutas[i:i + 64], imgsz=TAM, conf=0.01, max_det=50, device=0, verbose=False)):
        for (x0, y0, x1, y1), c in zip(res.boxes.xyxy.cpu().numpy(), res.boxes.conf.cpu().numpy()):
            pred_rows.append({"fname": f, "conf": float(c), "x0": x0, "y0": y0, "x1": x1, "y1": y1})
pred = pd.DataFrame(pred_rows)
pred.to_csv(os.path.join(W, "yolo_pred_test.csv"), index=False)
for _, r in tb.iterrows():
    gt = mascara(gt_cajas(r))
    pr = pred[pred.fname == r.fname].sort_values("conf", ascending=False)
    sel = pr[pr.conf >= UMB_YOLO]
    pt = 0
    if len(pr):
        b = pr.iloc[0]; cy, cx = int((b.y0 + b.y1) / 2), int((b.x0 + b.x1) / 2)
        pt = int(gt[min(cy, TAM - 1), min(cx, TAM - 1)])
    msk = mascara(sel[["x0", "y0", "x1", "y1"]].to_numpy())
    filas.append({"fname": r.fname, "fuente": "yolo", "p_tb": float(pr.conf.max()) if len(pr) else 0.0,
                  "pred": int(len(sel) > 0) * 2, "pointing": pt, "energia": np.nan, "iou": iou(msk, gt)})
    if r.fname in ejemplos:
        ejemplos[r.fname]["yolo"] = sel[["x0", "y0", "x1", "y1"]].to_numpy(); ejemplos[r.fname]["gt"] = gt_cajas(r)

xai = pd.DataFrame(filas)
xai.to_csv(os.path.join(W, "xai_por_imagen.csv"), index=False)
resumen = xai.groupby("fuente")[["pointing", "energia", "iou"]].mean().round(4)
res = {"experimento": "EXP-006", "imagenes_tb_con_cajas": int(len(tb)), "umbral_yolo": UMB_YOLO,
       "por_fuente": resumen.to_dict(orient="index"),
       "CE4_cumple": bool((resumen.drop(index="yolo", errors="ignore").pointing >= 0.70).any())}

# ------------------------------------------------------------- 4. Figura de ejemplos
fig, ax = plt.subplots(2, 3, figsize=(13, 9))
for a, (f, e) in zip(ax.flat, ejemplos.items()):
    a.imshow(cargar(f, TAM), cmap="gray"); a.imshow(e["cam"], cmap="jet", alpha=0.35)
    for x0, y0, x1, y1 in e.get("gt", []):
        a.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="lime", lw=2))
    for x0, y0, x1, y1 in e.get("yolo", []):
        a.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="red", lw=2, ls="--"))
    a.set_title(f, fontsize=9); a.axis("off")
fig.suptitle("Verde: cajas de radiólogos · Rojo: YOLO · Color: Grad-CAM del mejor clasificador")
fig.tight_layout(); fig.savefig(os.path.join(W, "ejemplos_explicaciones.png"), dpi=110)
res["tiempo_min"] = round((time.time() - T0) / 60, 1)
json.dump(res, open(os.path.join(W, "resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
