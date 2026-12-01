# tesis-tb

Código de la tesis **"Detección de lesiones de tuberculosis pulmonar y evaluación de explicaciones visuales en radiografías de tórax mediante aprendizaje profundo, Lima 2026"** (FISI – UNMSM).



## Cómo funciona

```
kaggle/<experimento>/      código + kernel-metadata.json de cada experimento
        │
        ▼  Actions → "Lanzar experimento"  (envía el código a Kaggle)
   Kaggle ejecuta (GPU o CPU)
        │
        ▼  Actions → "Recoger resultados"  (cada hora; también manual)
resultados/<experimento>/  estado.json, resumen.json, gráficos y log_final.txt
```

- Los **datos no se guardan en este repositorio**. Cada experimento los declara en `dataset_sources` y Kaggle los monta.
- Solo se descargan archivos livianos (≤ 5 MB). Los pesos de los modelos quedan en Kaggle o en Hugging Face Hub.
- Secretos necesarios (Settings → Secrets and variables → Actions): `KAGGLE_USERNAME` y `KAGGLE_KEY`.

## Experimentos

| Carpeta | ID | Qué hace | Acelerador |
|---|---|---|---|
| `01_auditoria` | EXP-001 | Estructura de los datos, conteos y duplicados | CPU |
| `02_particiones` | EXP-002 | Particiones 70/15/15 agrupando duplicados (CE1) | CPU |
| `03_yolo_baseline` | EXP-003 | Detector YOLO11s (CE2) | GPU T4 |
| `03b_yolo_particion_ingenua` | EXP-003b | Mismo YOLO con partición ingenua (efecto de la fuga) | GPU T4 |
| `04_clasificadores` | EXP-004 | DenseNet-121 (XRV) y EfficientNet-B0, 3 clases (CE3) | GPU T4 |
| `06_explicaciones` | EXP-006 | Grad-CAM, Grad-CAM++, EigenCAM vs cajas; YOLO en test (CE4, PC1, PC2) | GPU T4 |
| `07_yolo11m` | EXP-007 | Variante YOLO11m | GPU T4 |
| `08_prueba_externa` | EXP-008 | Shenzhen + Montgomery deduplicados (CE3 externo) | GPU T4 |
| `09_evaluacion_final` | EXP-009 | IC 95 %, perfil OMS, PC1, PC2 y tablas finales | CPU |
| `11_especificidad_nih` | EXP-011 | Falsos positivos de TB en 2000 radiografías NIH (sin hallazgos / hallazgos similares) | GPU T4 |
| `analisis/umbral_local.py` | EXP-010 | Recalibración local del umbral con 50/100 radiografías externas | CPU (local) |
| `analisis/especificidad_nih.py` | EXP-011b | Especificidad en NIH con umbral de validación y recalibrado | CPU (local) |

**Cola automática:** `cola.json`. Al terminar cada experimento, `seguir.yml` publica un resumen en el issue "Avances" y lanza el siguiente.

## Datos

| Dataset | Uso | Fuente |
|---|---|---|
| TBX11K (versión simplificada en Kaggle) | Entrenamiento, validación y test interno | Liu et al. (2020) · `vbookshelf/tbx11k-simplified` |
| Shenzhen y Montgomery | Validación externa (a nivel de imagen) | Jaeger et al. (2014) · `kmader/pulmonary-chest-xray-abnormalities` |
| NIH ChestX-ray14 | Especificidad frente a otras enfermedades (sin entrenar) | Wang et al. (2017) · `nih-chest-xrays/data` |
