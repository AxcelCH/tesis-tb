# Protocolo experimental (v1 · 29/11/2026)

Se fija **antes** de entrenar los modelos (regla de oro de la bitácora). Cualquier cambio posterior se registra con fecha y motivo.

## 1. Datos y particiones (OE1 · CE1)
- **Entrenamiento y test interno:** las 8400 imágenes etiquetadas de TBX11K (train + val oficiales). El test oficial no se usa: no tiene etiquetas y contiene imágenes de Shenzhen y Montgomery (EXP-001).
- **Clases:** `sano`, `enfermo_no_tb`, `tb`. TB activa y latente se agrupan en `tb` (D-011).
- **Particiones (EXP-002):** 70 / 15 / 15 (train / val / test), estratificadas por clase y **agrupando duplicados** (MD5 + dHash de 256 bits, distancia ≤ 8). TBX11K no trae ID de paciente; el grupo de duplicados hace de "paciente". Semilla 42.
- **Validación externa:** Shenzhen (662) y Montgomery (138), solo a nivel de imagen (TB frente a normal). EXP-001 confirmó que no comparten imágenes con el TBX11K etiquetado.
- **CE1 se cumple** si hay 0 grupos partidos y 0 pares duplicados entre particiones.

## 2. Detector (OE2 · CE2)
- YOLO11s preentrenado en COCO · imágenes de 512 px · 80 épocas, *early stopping* con paciencia 20 · batch 32 · semilla 42 · aumento de datos por defecto de Ultralytics.
- Una clase (`tb`). Las imágenes sin TB entran como fondo.
- Selección del modelo: mejor mAP50-95 en val. Variante a comparar: YOLO11m.
- **CE2:** AP50 ≥ 0.50 en el test interno con **todas** las imágenes. También se informa AP50 solo con imágenes TB (comparable con Liu et al., 2024) y AP50-95.

## 3. Clasificador (OE3 · CE3)
- Dos variantes: **DenseNet-121 preentrenada en radiografías (TorchXRayVision)** y **EfficientNet-B0 preentrenada en ImageNet (timm)**.
- 3 clases · entropía cruzada ponderada por la frecuencia de clase · AdamW (lr 1e-4) · hasta 30 épocas con *early stopping* por AUC macro en val · aumento: rotación ±10°, brillo y contraste. Sin volteo horizontal (la anatomía no es simétrica).
- **Punto de operación:** umbral sobre P(tb) elegido en val para sensibilidad ≥ 0.90. Se aplica sin recalibrar al test interno y a los externos.
- **CE3:** sensibilidad ≥ 0.90 con especificidad ≥ 0.70 para TB en el test interno. Se informan además AUC, F1 por clase y matriz de confusión. En externos: AUC, sensibilidad y especificidad (TB frente a normal).

## 4. Explicaciones visuales (OE4 · CE4 · PC1)
- Métodos: **Grad-CAM, Grad-CAM++ y EigenCAM** (`pytorch-grad-cam`), sobre la última capa convolucional del mejor clasificador, para la clase `tb`. Score-CAM queda fuera por costo.
- Se evalúan en las imágenes TB del test interno, contra los recuadros de TBX11K:
  - **Pointing game:** acierto si el píxel de máxima activación cae dentro de algún recuadro.
  - **IoU:** mapa binarizado (15 % de píxeles más activos) frente a la unión de recuadros.
  - **Energía dentro del recuadro:** fracción de la activación total que cae en los recuadros.
- **CE4:** al menos un método con pointing game ≥ 0.70.
- **PC1:** IoU por imagen del detector (cajas predichas) frente al mejor método CAM → prueba de Wilcoxon pareada.
- PC2 (explicaciones de aciertos frente a errores) pasa a trabajo futuro, salvo que sobre tiempo.

## 5. Estadística y reproducibilidad
- IC 95 % por bootstrap (1000 remuestreos por imagen) para todas las métricas principales.
- α = 0.05.
- Código en GitHub (`AxcelCH/tesis-tb`), ejecución en Kaggle con versión de kernel registrada, semilla fija. Cada experimento deja `resumen.json` en `resultados/`.

## 6. Experimentos previstos
| ID | Qué | Acelerador | Criterio |
|---|---|---|---|
| EXP-001 | Auditoría de datos | CPU | CE1 (insumo) |
| EXP-002 | Particiones | CPU | CE1 |
| EXP-003 | YOLO11s baseline | GPU | CE2 |
| EXP-003b | YOLO11s con partición ingenua por imagen (efecto de la fuga, D-023) | GPU | CE1 (aporte) |
| EXP-004 | Clasificadores (DenseNet-XRV, EfficientNet-B0) | GPU | CE3 |
| EXP-005 | *Fusionado en EXP-009* | — | — |
| EXP-006 | Explicaciones (3 métodos) + PC1 | GPU | CE4, PC1 |
| EXP-007 | YOLO11m (variante) | GPU | CE2 |
| EXP-008 | Prueba externa Shenzhen + Montgomery deduplicados, umbral de val | GPU | CE3 |
| EXP-009 | Evaluación final: IC 95 % bootstrap, perfil OMS, PC1, PC2, tablas | CPU | CE2–CE4 |

La cola automática (`cola.json`) los corre en este orden: 004 → 003b → 006 → 008 → 009 → 007.
