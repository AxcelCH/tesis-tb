# tesis-tb

Código de la tesis **"Detección de lesiones de tuberculosis pulmonar y evaluación de explicaciones visuales en radiografías de tórax mediante aprendizaje profundo, Lima 2026"** (FISI – UNMSM).

Autor: Jeremi Axcel Cortez Hijar · Asesor: Santiago Domingo Moquillaza Henríquez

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

## Datos

| Dataset | Uso | Fuente |
|---|---|---|
| TBX11K (versión simplificada en Kaggle) | Entrenamiento, validación y test interno | Liu et al. (2020) · `vbookshelf/tbx11k-simplified` |
| Shenzhen y Montgomery | Validación externa (a nivel de imagen) | Jaeger et al. (2014) · `kmader/pulmonary-chest-xray-abnormalities` |
