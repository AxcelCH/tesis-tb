## Tabla A. Detección de lesiones (test interno)

| Modelo | AP50 [IC 95 %] | ¿CE2 (≥ 0,50)? |
|---|---|---|
| YOLO11s | 0.684 [0.610–0.765] | Sí |

## Tabla B. Tamizaje por imagen: TB sí o no

| Conjunto | Modelo | n | AUC [IC 95 %] | Sensibilidad [IC 95 %] | Especificidad [IC 95 %] | ¿Perfil OMS? |
|---|---|---|---|---|---|---|
| Interno | yolo | 1260 | 0.982 [0.965–0.994] | 0.825 [0.752–0.892] | 0.990 [0.983–0.995] | No |
| Interno | densenet_xrv | 1260 | 0.997 [0.994–0.999] | 0.908 [0.852–0.955] | 0.996 [0.991–0.999] | Sí |
| Interno | effnet_b0 | 1260 | 1.000 [0.999–1.000] | 0.917 [0.862–0.965] | 1.000 [1.000–1.000] | Sí |
| Externo | Shenzhen:yolo | 662 | 0.962 [0.949–0.975] | 0.661 [0.610–0.709] | 0.985 [0.969–0.997] | No |
| Externo | Shenzhen:densenet_xrv | 662 | 0.813 [0.781–0.847] | 0.720 [0.673–0.767] | 0.791 [0.746–0.836] | No |
| Externo | Shenzhen:effnet_b0 | 662 | 0.625 [0.581–0.666] | 0.574 [0.520–0.627] | 0.574 [0.519–0.627] | No |
| Externo | Montgomery:yolo | 138 | 0.909 [0.850–0.959] | 0.603 [0.472–0.734] | 1.000 [1.000–1.000] | No |
| Externo | Montgomery:densenet_xrv | 138 | 0.523 [0.429–0.624] | 0.035 [0.000–0.091] | 0.988 [0.960–1.000] | No |
| Externo | Montgomery:effnet_b0 | 138 | 0.659 [0.561–0.756] | 0.241 [0.140–0.353] | 0.938 [0.881–0.987] | No |
| Externo | ambas:yolo | 800 | 0.955 [0.941–0.968] | 0.652 [0.607–0.699] | 0.988 [0.976–0.998] | No |
| Externo | ambas:densenet_xrv | 800 | 0.747 [0.709–0.782] | 0.619 [0.572–0.667] | 0.830 [0.792–0.864] | No |
| Externo | ambas:effnet_b0 | 800 | 0.634 [0.595–0.673] | 0.525 [0.475–0.574] | 0.645 [0.599–0.694] | No |

## Tabla C. Explicaciones frente a las cajas de los radiólogos

| Fuente | n | Pointing game [IC 95 %] | IoU | Energía en caja |
|---|---|---|---|---|
| yolo | 120 | 0.925 [0.875–0.967] | 0.538 | — |
| effnet_b0:gradcam | 120 | 0.592 [0.500–0.675] | 0.200 | 0.147 |
| effnet_b0:gradcampp | 120 | 0.583 [0.492–0.675] | 0.198 | 0.147 |
| effnet_b0:eigencam | 120 | 0.383 [0.292–0.475] | 0.154 | 0.249 |
| densenet_xrv:eigencam | 120 | 0.233 [0.158–0.308] | 0.136 | 0.167 |
| densenet_xrv:gradcam | 120 | 0.225 [0.158–0.300] | 0.160 | 0.141 |
| densenet_xrv:gradcampp | 120 | 0.225 [0.150–0.300] | 0.165 | 0.15 |

PC1 (Wilcoxon, IoU YOLO 0.538 vs effnet_b0:gradcam 0.2004): p = 1.7987283199594302e-17
PC2 (Mann-Whitney, IoU aciertos 0.2016 vs errores 0.0583): p = 0.31183368566879377

## Tabla D. Efecto de la fuga (EXP-003 vs EXP-003b)

| Partición | AP50 | AUC | Test con duplicado en train |
|---|---|---|---|
| Por grupos (sin fuga) | 0.6634 | 0.9818 | 0 |
| Ingenua (por imagen) | 0.6976 | 0.9892 | 31 |