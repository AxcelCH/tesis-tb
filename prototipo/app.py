"""
Prototipo web del sistema de apoyo al tamizaje de tuberculosis (OE5 / CE5).
Entrada: una radiografía de tórax frontal. Salida: probabilidad por clase, decisión con el umbral de validación,
cajas de lesión del detector YOLO, mapa de calor Grad-CAM del clasificador y tiempo de respuesta.
Uso académico: NO es un dispositivo médico ni reemplaza el diagnóstico de un profesional.
"""
import json, time
import spaces
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F, gradio as gr
from PIL import Image, ImageDraw
import torchxrayvision as xrv, timm
from ultralytics import YOLO
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
import matplotlib.cm as cm

CFG = json.load(open("modelo.json"))
CLASES = ["Sano", "Enfermo (no TB)", "Tuberculosis"]
IMG, TAM = 384, 512


class Clf(nn.Module):
    def __init__(self, tipo):
        super().__init__()
        self.tipo = tipo
        if tipo == "densenet_xrv":
            self.body = xrv.models.DenseNet(weights=None).features; nf = 1024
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


# Todo corre en CPU (≈3 s por imagen): así el prototipo no depende de la cuota diaria de ZeroGPU,
# que en cuentas gratuitas se agota en pocos minutos de uso.
DEV = torch.device("cpu")
torch.set_num_threads(2)
clf = Clf(CFG["clasificador"]).eval()
clf.load_state_dict(torch.load(CFG["pesos_clasificador"], map_location="cpu"))
clf.to(DEV)
yolo = YOLO(CFG["pesos_yolo"])   # el detector corre en CPU (~0,5 s a 512 px)


@spaces.GPU(duration=5)
def _gpu_no_usado():
    """ZeroGPU exige al menos una función decorada al iniciar; esta nunca se llama."""
    return None


def clasificar(x):
    """Probabilidades y mapa Grad-CAM de la clase TB. Devuelve solo arreglos numpy (cruzan el límite de proceso)."""
    x = x.to(DEV)
    with torch.no_grad():
        p = F.softmax(clf(x), 1)[0].cpu().numpy()
    with GradCAM(model=clf, target_layers=[clf.capa_cam()]) as cam:
        h = cam(input_tensor=x, targets=[ClassifierOutputTarget(2)])[0]
    return p, h


def analizar(imagen):
    if imagen is None:
        return None, None, None, "Sube una radiografía."
    t0 = time.time()
    gris = imagen.convert("L")
    base = gris.resize((TAM, TAM), Image.BILINEAR)
    x = torch.from_numpy(np.asarray(gris.resize((IMG, IMG), Image.BILINEAR), dtype=np.float32) / 255.0)[None, None]
    p, h = clasificar(x)
    h = np.asarray(Image.fromarray(h.astype(np.float32)).resize((TAM, TAM), Image.BILINEAR))
    calor = (cm.jet(h)[..., :3] * 255).astype(np.uint8)
    mapa = Image.blend(base.convert("RGB"), Image.fromarray(calor), 0.35)

    det = yolo.predict(base.convert("RGB"), imgsz=TAM, conf=CFG["umbral_yolo"], device="cpu", verbose=False)[0]
    cajas = base.convert("RGB"); d = ImageDraw.Draw(cajas)
    for (x0, y0, x1, y1), c in zip(det.boxes.xyxy.numpy(), det.boxes.conf.numpy()):
        d.rectangle([x0, y0, x1, y1], outline=(255, 40, 40), width=3)
        d.text((x0 + 3, max(0, y0 - 12)), f"TB {c:.2f}", fill=(255, 40, 40))

    u = CFG["umbral_clasificador"]
    if p[2] >= u or len(det.boxes) > 0:
        decision = "⚠️ Sospecha de tuberculosis: derivar a evaluación"
    elif p[2] >= 0.5:
        decision = "🟡 Resultado indeterminado: la probabilidad de TB es alta, pero no supera el umbral de tamizaje. Revisar"
    else:
        decision = "✅ Sin hallazgos sugestivos de TB"
    seg = time.time() - t0
    texto = (f"### {decision}\n\n"
             f"- Probabilidad de TB (clasificador): {p[2]:.1%} · umbral de tamizaje elegido en validación: {u:.4f}\n"
             f"- Lesiones marcadas por el detector: {len(det.boxes)}\n"
             f"- Tiempo de respuesta: {seg:.1f} s\n\n"
             "_Herramienta académica de apoyo al tamizaje. No reemplaza el diagnóstico médico._")
    return {c: float(v) for c, v in zip(CLASES, p)}, cajas, mapa, texto


with gr.Blocks(title="Tamizaje de TB en radiografías de tórax") as demo:
    gr.Markdown("# Apoyo al tamizaje de tuberculosis en radiografías de tórax\n"
                "Sube una radiografía **frontal** (PNG o JPG). El sistema estima la probabilidad de cada clase, "
                "marca las posibles lesiones de TB y muestra en qué zonas se fijó el clasificador.\n\n"
                "Tesis UNMSM-FISI, 2026 · Detector YOLO11 + clasificador " + CFG["clasificador"] + " + Grad-CAM.")
    with gr.Row():
        with gr.Column():
            entrada = gr.Image(type="pil", label="Radiografía (se analiza al subirla)", height=380)
            boton = gr.Button("Analizar de nuevo", variant="primary")
        with gr.Column():
            texto = gr.Markdown("Sube una radiografía para ver el resultado.")
            probs = gr.Label(label="Salida del clasificador por clase (probabilidad sin calibrar)", num_top_classes=3)
    with gr.Row():
        salida_cajas = gr.Image(label="Lesiones detectadas (YOLO)", height=380)
        salida_mapa = gr.Image(label="Mapa de calor (Grad-CAM, clase TB)", height=380)
    salidas = [probs, salida_cajas, salida_mapa, texto]
    entrada.upload(analizar, entrada, salidas)
    boton.click(analizar, entrada, salidas)

if __name__ == "__main__":
    demo.launch()
