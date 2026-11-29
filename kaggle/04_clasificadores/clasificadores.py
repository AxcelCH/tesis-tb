"""
EXP-004 · Clasificadores de 3 clases (OE3 / CE3)
================================================
Corre en GPU (T4). Usa las particiones de EXP-002.
Clases: sano (0), enfermo_no_tb (1), tb (2).

Modelos (transferencia de aprendizaje):
  - densenet_xrv : DenseNet-121 preentrenado en radiografías (TorchXRayVision, "densenet121-res224-all")
  - effnet_b0    : EfficientNet-B0 preentrenado en ImageNet (timm)

Para cada modelo: entrena con pérdida ponderada por clase, guarda el mejor según AUC de TB en val,
elige en val el umbral de TB para sensibilidad ≥ 0.90 y reporta en test.
Salidas: resumen.json, prob_<modelo>_{val,test}.csv, clf_<modelo>.pt (pesos), curvas por época.
"""
import glob, json, os, subprocess, sys, time
T0 = time.time()
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "torchxrayvision", "timm"], check=True)

import numpy as np, pandas as pd, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image
from sklearn.metrics import roc_auc_score, f1_score, confusion_matrix
import torchxrayvision as xrv, timm

SEED, IMG, EPOCHS, PATIENCE, BATCH, LR = 42, 384, 20, 5, 32, 3e-4
torch.manual_seed(SEED); np.random.seed(SEED)
W, DEV = "/kaggle/working", "cuda"
CLASES = ["sano", "enfermo_no_tb", "tb"]
splits = pd.read_csv(glob.glob("/kaggle/input/**/splits.csv", recursive=True)[0])
DIR = os.path.dirname(glob.glob("/kaggle/input/**/tbx11k-simplified/images/*.png", recursive=True)[0])


class Clf(nn.Module):
    """Recibe imágenes en gris [0,1] (B,1,H,W); normaliza según el modelo; devuelve logits de 3 clases."""
    def __init__(self, tipo):
        super().__init__()
        self.tipo = tipo
        if tipo == "densenet_xrv":
            self.body = xrv.models.DenseNet(weights="densenet121-res224-all").features
            nf = 1024
        else:
            self.body = timm.create_model("efficientnet_b0", pretrained=True, num_classes=0, global_pool="")
            nf = self.body.num_features
        self.head = nn.Linear(nf, 3)
        self.register_buffer("mean", torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1))

    def capa_cam(self):
        return self.body.norm5 if self.tipo == "densenet_xrv" else self.body.bn2

    def forward(self, x):
        if self.tipo == "densenet_xrv":
            x = x * 2048 - 1024
        else:
            x = (x.repeat(1, 3, 1, 1) - self.mean) / self.std
        f = F.relu(self.body(x))
        return self.head(F.adaptive_avg_pool2d(f, 1).flatten(1))


class DS(torch.utils.data.Dataset):
    def __init__(self, df, aug):
        self.f, self.y, self.aug = df.fname.tolist(), df.clase.map(CLASES.index).tolist(), aug
    def __len__(self): return len(self.f)
    def __getitem__(self, i):
        im = Image.open(os.path.join(DIR, self.f[i])).convert("L").resize((IMG, IMG), Image.BILINEAR)
        x = torch.from_numpy(np.asarray(im, dtype=np.float32) / 255.0)[None]
        if self.aug:
            if torch.rand(1) < 0.5: x = x.flip(-1)
            ang = float(torch.empty(1).uniform_(-7, 7)); sc = float(torch.empty(1).uniform_(0.9, 1.1))
            th = torch.tensor([[sc * np.cos(np.radians(ang)), -sc * np.sin(np.radians(ang)), 0],
                               [sc * np.sin(np.radians(ang)), sc * np.cos(np.radians(ang)), 0]], dtype=torch.float32)
            g = F.affine_grid(th[None], (1, 1, IMG, IMG), align_corners=False)
            x = F.grid_sample(x[None], g, padding_mode="border", align_corners=False)[0]
            x = ((x - 0.5) * float(torch.empty(1).uniform_(0.85, 1.15)) + 0.5 + float(torch.empty(1).uniform_(-0.08, 0.08))).clamp(0, 1)
        return x, self.y[i]


def cargador(part, aug, shuffle):
    return torch.utils.data.DataLoader(DS(splits[splits.particion == part], aug), batch_size=BATCH,
                                       shuffle=shuffle, num_workers=4, pin_memory=True)


@torch.no_grad()
def predecir(m, dl):
    m.eval(); P, Y = [], []
    for x, y in dl:
        with torch.autocast("cuda", dtype=torch.float16):
            P.append(F.softmax(m(x.to(DEV)).float(), 1).cpu()); Y.append(y)
    return torch.cat(P).numpy(), torch.cat(Y).numpy()


def metricas(P, Y, umbral):
    ytb, ptb = (Y == 2).astype(int), P[:, 2]
    pred = ptb >= umbral
    return {"AUC_tb": round(float(roc_auc_score(ytb, ptb)), 4),
            "AUC_macro_ovr": round(float(roc_auc_score(Y, P, multi_class="ovr")), 4),
            "F1_por_clase": dict(zip(CLASES, [round(float(v), 4) for v in f1_score(Y, P.argmax(1), average=None)])),
            "exactitud": round(float((P.argmax(1) == Y).mean()), 4),
            "matriz_confusion": confusion_matrix(Y, P.argmax(1)).tolist(),
            "sensibilidad_tb": round(float(pred[ytb == 1].mean()), 4),
            "especificidad_tb": round(float((~pred[ytb == 0]).mean()), 4)}


res = {"experimento": "EXP-004", "config": dict(img=IMG, epochs=EPOCHS, patience=PATIENCE, batch=BATCH, lr=LR, seed=SEED),
       "imagenes": splits.particion.value_counts().to_dict(), "modelos": {}}
dl_tr, dl_va, dl_te = cargador("train", True, True), cargador("val", False, False), cargador("test", False, False)
n = splits[splits.particion == "train"].clase.value_counts().reindex(CLASES).to_numpy()
peso = torch.tensor(n.sum() / (3 * n), dtype=torch.float32, device=DEV)

for tipo in ["densenet_xrv", "effnet_b0"]:
    t0 = time.time()
    m = Clf(tipo).to(DEV)
    opt = torch.optim.AdamW(m.parameters(), lr=LR, weight_decay=1e-4)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=LR, total_steps=EPOCHS * len(dl_tr), pct_start=0.1)
    scaler = torch.cuda.amp.GradScaler()
    mejor, sin_mejora, hist = -1, 0, []
    for ep in range(EPOCHS):
        m.train(); perdida = 0.0
        for x, y in dl_tr:
            x, y = x.to(DEV, non_blocking=True), y.to(DEV)
            with torch.autocast("cuda", dtype=torch.float16):
                loss = F.cross_entropy(m(x), y, weight=peso)
            opt.zero_grad(set_to_none=True); scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); sch.step()
            perdida += loss.item() * len(y)
        P, Y = predecir(m, dl_va)
        auc = roc_auc_score((Y == 2).astype(int), P[:, 2])
        hist.append({"epoca": ep + 1, "perdida_train": perdida / len(dl_tr.dataset), "auc_tb_val": auc})
        print(tipo, hist[-1], flush=True)
        if auc > mejor:
            mejor, sin_mejora = auc, 0
            torch.save(m.state_dict(), os.path.join(W, f"clf_{tipo}.pt"))
        else:
            sin_mejora += 1
            if sin_mejora >= PATIENCE: break
    m.load_state_dict(torch.load(os.path.join(W, f"clf_{tipo}.pt")))
    Pv, Yv = predecir(m, dl_va); Pt, Yt = predecir(m, dl_te)
    s_tb = np.sort(Pv[Yv == 2, 2])[::-1]
    umbral = float(s_tb[int(np.ceil(0.90 * len(s_tb))) - 1])   # menor umbral que deja sens ≥ 0.90 en val
    for part, P_, Y_ in [("val", Pv, Yv), ("test", Pt, Yt)]:
        d = splits[splits.particion == part][["fname"]].copy()
        d["y"] = Y_; d[["p_sano", "p_no_tb", "p_tb"]] = P_
        d.to_csv(os.path.join(W, f"prob_{tipo}_{part}.csv"), index=False)
    pd.DataFrame(hist).to_csv(os.path.join(W, f"historia_{tipo}.csv"), index=False)
    res["modelos"][tipo] = {"umbral_tb_val": round(umbral, 4), "mejor_auc_tb_val": round(float(mejor), 4),
                            "epocas": len(hist), "val": metricas(Pv, Yv, umbral), "test": metricas(Pt, Yt, umbral),
                            "minutos": round((time.time() - t0) / 60, 1)}
    print(json.dumps(res["modelos"][tipo], indent=1), flush=True)

res["mejor_modelo"] = max(res["modelos"], key=lambda k: res["modelos"][k]["mejor_auc_tb_val"])
res["CE3_cumple_test"] = {k: v["test"]["sensibilidad_tb"] >= 0.90 and v["test"]["especificidad_tb"] >= 0.70
                          for k, v in res["modelos"].items()}
res["tiempo_min"] = round((time.time() - T0) / 60, 1)
json.dump(res, open(os.path.join(W, "resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
