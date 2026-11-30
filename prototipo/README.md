---
title: Tamizaje de TB en radiografías de tórax
emoji: 🫁
colorFrom: blue
colorTo: gray
sdk: gradio
app_file: app.py
python_version: "3.12"
pinned: false
license: mit
---

Prototipo de la tesis *Detección de lesiones de tuberculosis pulmonar y evaluación de explicaciones visuales en radiografías de tórax mediante aprendizaje profundo, Lima 2026* (UNMSM, FISI).

- **Detector:** YOLO11s entrenado con las cajas de lesión de TBX11K.
- **Clasificador:** 3 clases (sano, enfermo no-TB, TB) con transferencia de aprendizaje.
- **Explicación:** Grad-CAM de la clase TB.

Herramienta académica de apoyo al tamizaje. **No es un dispositivo médico** ni reemplaza el diagnóstico de un profesional.
Código: https://github.com/AxcelCH/tesis-tb
