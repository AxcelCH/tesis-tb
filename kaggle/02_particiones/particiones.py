"""
EXP-002 · Particiones sin fuga de información (OE1 / CE1)
========================================================
Corre en CPU. Usa solo las 8400 imágenes etiquetadas de TBX11K (train + val oficiales);
el test oficial no tiene etiquetas y además contiene imágenes de Shenzhen y Montgomery (EXP-001).

Pasos:
  1. Lee data.csv (una fila por recuadro) y lo resume a una fila por imagen.
  2. Agrupa imágenes duplicadas o casi idénticas (MD5 + dHash de 256 bits, distancia ≤ 8),
     porque TBX11K no trae ID de paciente: el grupo de duplicados hace de "paciente".
  3. Reparte los grupos en train / val / test (70 / 15 / 15), estratificando por clase.
     Un grupo entero va siempre a la misma partición → 0 duplicados entre particiones.
  4. Verifica CE1 y guarda:
       - splits.csv     → fname, clase, grupo, particion, n_cajas, cajas (JSON en píxeles x,y,w,h)
       - resumen.json   → conteos por partición y clase, verificación de CE1, formato de bbox
"""
import ast
import glob
import hashlib
import json
import os
import time

import numpy as np
import pandas as pd
from PIL import Image

T0 = time.time()
SEMILLA = 42
PROP = {"train": 0.70, "val": 0.15, "test": 0.15}
UMBRAL = 8
SALIDA = "/kaggle/working"
rng = np.random.default_rng(SEMILLA)

csv_path = glob.glob("/kaggle/input/**/tbx11k-simplified/data.csv", recursive=True)[0]
raiz = os.path.dirname(csv_path)
dir_img = os.path.join(raiz, "images")
df = pd.read_csv(csv_path)
resumen = {"experimento": "EXP-002", "csv": csv_path, "filas_csv": len(df),
           "ejemplos_bbox": df.loc[df["bbox"] != "none", "bbox"].head(3).tolist()}


# ------------------------------------------------------------- 1. Una fila por imagen
def parse_bbox(s):
    """Devuelve [x, y, w, h] en píxeles o None. Acepta dict o lista en texto."""
    if not isinstance(s, str) or s.strip().lower() in ("none", "nan", ""):
        return None
    v = ast.literal_eval(s)
    if isinstance(v, dict):
        return [float(v["xmin"]), float(v["ymin"]), float(v["width"]), float(v["height"])]
    v = [float(x) for x in v]
    return v[:4]


df["caja"] = df["bbox"].map(parse_bbox)
clase_map = {"healthy": "sano", "sick_but_no_tb": "enfermo_no_tb", "tb": "tb"}
img = (df.groupby("fname")
         .agg(clase=("image_type", lambda s: clase_map[s.iloc[0]]),
              fuente_oficial=("source", "first"),
              tb_type=("tb_type", lambda s: ";".join(sorted(set(s)))),
              cajas=("caja", lambda s: [c for c in s if c is not None]))
         .reset_index())
img["n_cajas"] = img["cajas"].map(len)
img = img[img["fname"].map(lambda f: os.path.exists(os.path.join(dir_img, f)))].reset_index(drop=True)
resumen["imagenes"] = int(len(img))
resumen["imagenes_por_clase"] = img["clase"].value_counts().to_dict()
resumen["tb_sin_cajas"] = int(((img.clase == "tb") & (img.n_cajas == 0)).sum())
resumen["cajas_totales"] = int(img["n_cajas"].sum())


# ------------------------------------------------------------- 2. Grupos de duplicados
def dhash_md5(ruta):
    with open(ruta, "rb") as f:
        md5 = hashlib.md5(f.read()).hexdigest()
    with Image.open(ruta) as im:
        a = np.asarray(im.convert("L").resize((17, 16), Image.Resampling.LANCZOS), dtype=np.int16)
    return md5, np.packbits((a[:, 1:] > a[:, :-1]).flatten())

hs = [dhash_md5(os.path.join(dir_img, f)) for f in img["fname"]]
img["md5"] = [h[0] for h in hs]
H = np.stack([h[1] for h in hs])
N = len(H)

padre = list(range(N))
def raiz_uf(i):
    while padre[i] != i:
        padre[i] = padre[padre[i]]
        i = padre[i]
    return i
def unir(a, b):
    ra, rb = raiz_uf(a), raiz_uf(b)
    if ra != rb:
        padre[rb] = ra

for _, idx in img.groupby("md5").groups.items():
    idx = list(idx)
    for j in idx[1:]:
        unir(idx[0], j)
POP = np.array([bin(x).count("1") for x in range(256)], dtype=np.uint8)
n_pares = 0
for ini in range(0, N, 256):
    fin = min(ini + 256, N)
    d = POP[np.bitwise_xor(H[ini:fin, None, :], H[None, :, :])].sum(axis=2, dtype=np.int16)
    for a, b in zip(*np.nonzero(d <= UMBRAL)):
        a = int(a) + ini
        if a < b:
            unir(a, int(b)); n_pares += 1
img["grupo"] = [raiz_uf(i) for i in range(N)]
tam = img.groupby("grupo").size()
mixtos = img.groupby("grupo")["clase"].nunique()
resumen["duplicados"] = {
    "pares_detectados": n_pares,
    "grupos_con_mas_de_una_imagen": int((tam > 1).sum()),
    "imagenes_en_esos_grupos": int(tam[tam > 1].sum()),
    "grupos_con_clases_distintas": int((mixtos > 1).sum()),
    "ejemplos_clases_distintas": [img.loc[img.grupo == g, ["fname", "clase"]].values.tolist()
                                  for g in mixtos[mixtos > 1].index[:5]],
}


# ------------------------------------------------------------- 3. Partición estratificada por grupos
# La clase del grupo es la "peor" de sus imágenes (tb > enfermo_no_tb > sano).
prioridad = {"sano": 0, "enfermo_no_tb": 1, "tb": 2}
g_clase = img.groupby("grupo")["clase"].agg(lambda s: max(s, key=prioridad.get))
asign = {}
for c in ["tb", "enfermo_no_tb", "sano"]:
    grupos = np.array(g_clase[g_clase == c].index.to_numpy(), copy=True)
    rng.shuffle(grupos)
    n_img = tam.loc[grupos].to_numpy()
    acum = np.cumsum(n_img) / n_img.sum()
    for g, a in zip(grupos, acum):
        asign[g] = "train" if a <= PROP["train"] else ("val" if a <= PROP["train"] + PROP["val"] else "test")
img["particion"] = img["grupo"].map(asign)


# ------------------------------------------------------------- 4. Verificación CE1 y salida
cruzados = int((img.groupby("grupo")["particion"].nunique() > 1).sum())
# chequeo independiente: ¿algún par casi idéntico quedó en particiones distintas?
part = img["particion"].to_numpy()
fuga = 0
for ini in range(0, N, 256):
    fin = min(ini + 256, N)
    d = POP[np.bitwise_xor(H[ini:fin, None, :], H[None, :, :])].sum(axis=2, dtype=np.int16)
    a, b = np.nonzero(d <= UMBRAL)
    fuga += int(((part[a + ini] != part[b]) & (a + ini < b)).sum())

tabla = img.pivot_table(index="particion", columns="clase", values="fname", aggfunc="count", fill_value=0)
resumen["particiones"] = {p: {c: int(tabla.loc[p, c]) for c in tabla.columns} for p in tabla.index}
resumen["proporcion_tb_por_particion"] = {p: round(float(tabla.loc[p, "tb"] / tabla.loc[p].sum()), 4)
                                          for p in tabla.index}
resumen["cajas_por_particion"] = img.groupby("particion")["n_cajas"].sum().astype(int).to_dict()
resumen["CE1"] = {"grupos_partidos": cruzados, "pares_duplicados_entre_particiones": fuga,
                  "cumple": cruzados == 0 and fuga == 0}
resumen["semilla"] = SEMILLA
resumen["umbral_dhash"] = UMBRAL
resumen["tiempo_s"] = round(time.time() - T0, 1)

img["cajas"] = img["cajas"].map(json.dumps)
img[["fname", "clase", "tb_type", "fuente_oficial", "grupo", "particion", "n_cajas", "cajas"]] \
    .to_csv(os.path.join(SALIDA, "splits.csv"), index=False)
with open(os.path.join(SALIDA, "resumen.json"), "w", encoding="utf-8") as f:
    json.dump(resumen, f, ensure_ascii=False, indent=2, default=str)
print(json.dumps(resumen, ensure_ascii=False, indent=2, default=str))
