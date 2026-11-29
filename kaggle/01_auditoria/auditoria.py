"""
EXP-001 · Auditoría de datos (OE1 / CE1)
=======================================
Qué hace este script (corre en CPU, no gasta cuota de GPU):
  1. Explora /kaggle/input y describe la estructura real de los datasets
     (carpetas, número de imágenes y columnas de los CSV).
  2. Cuenta las imágenes por fuente (TBX11K, Shenzhen, Montgomery) y por etiqueta.
  3. Busca imágenes duplicadas:
       - exactas: mismo contenido de archivo (hash MD5);
       - casi idénticas: hash perceptual dHash de 256 bits; dos imágenes se
         consideran candidatas si su distancia de Hamming es pequeña.
  4. Guarda en /kaggle/working:
       - resumen.json          → lo que se revisa en el repositorio
       - pares_cercanos.csv    → pares candidatos a duplicado
       - pares_cercanos.png    → los pares más cercanos entre fuentes, para revisarlos a ojo

Este primer run también sirve para probar el circuito GitHub → Kaggle → GitHub.
"""
import glob
import hashlib
import json
import os
import time
from collections import Counter, defaultdict

import numpy as np
import pandas as pd
from PIL import Image

T0 = time.time()
ENTRADA = "/kaggle/input"
SALIDA = "/kaggle/working"
EXT_IMG = (".png", ".jpg", ".jpeg")
HASH_SIZE = 16              # dHash de 16x16 = 256 bits
UMBRALES = [0, 4, 8, 12, 16]
MAX_PARES_CSV = 3000

resumen = {"experimento": "EXP-001", "descripcion": "Auditoría de datos (CE1)"}


# ---------------------------------------------------------------- 1. Estructura
def describir_estructura(raiz, profundidad=4):
    filas = []
    for dirpath, dirnames, filenames in os.walk(raiz):
        nivel = dirpath[len(raiz):].count(os.sep)
        if nivel > profundidad:
            dirnames[:] = []
            continue
        n_img = sum(f.lower().endswith(EXT_IMG) for f in filenames)
        otros = sorted({os.path.splitext(f)[1].lower() for f in filenames} - set(EXT_IMG))
        if n_img or otros:
            filas.append({"carpeta": os.path.relpath(dirpath, raiz), "imagenes": n_img,
                          "otros_tipos": otros[:10]})
    return filas


resumen["estructura"] = describir_estructura(ENTRADA)


# ---------------------------------------------------------------- 2. Inventario
def fuente_de(ruta):
    r = ruta.lower()
    if "tbx11k" in r:
        return "TBX11K"
    if "montgomery" in r or "mcucxr" in r:
        return "Montgomery"
    if "chinaset" in r or "chncxr" in r or "shenzhen" in r:
        return "Shenzhen"
    return "otro"


def etiqueta_nlm(ruta):
    """Shenzhen y Montgomery codifican la etiqueta al final del nombre: _0 normal, _1 TB."""
    base = os.path.splitext(os.path.basename(ruta))[0]
    return {"0": "normal", "1": "tb"}.get(base[-1], "?") if "_" in base else "?"


imagenes = [p for p in glob.glob(os.path.join(ENTRADA, "**", "*"), recursive=True)
            if p.lower().endswith(EXT_IMG)]
# Algunos datasets traen máscaras pulmonares; no son radiografías y se excluyen
imagenes = [p for p in imagenes if "mask" not in p.lower()]
df = pd.DataFrame({"ruta": imagenes})
df["fuente"] = df["ruta"].map(fuente_de)
df["etiqueta_archivo"] = [etiqueta_nlm(p) if f in ("Shenzhen", "Montgomery") else ""
                          for p, f in zip(df["ruta"], df["fuente"])]
df["carpeta"] = df["ruta"].map(lambda p: os.path.relpath(os.path.dirname(p), ENTRADA))

resumen["imagenes_por_fuente"] = df["fuente"].value_counts().to_dict()
resumen["imagenes_por_carpeta"] = df["carpeta"].value_counts().head(30).to_dict()
resumen["externos_por_etiqueta"] = {
    f"{f}:{e}": int(n) for (f, e), n in
    df[df["fuente"].isin(["Shenzhen", "Montgomery"])].groupby(["fuente", "etiqueta_archivo"]).size().items()}


# ---------------------------------------------------------------- 3. CSV de TBX11K
csvs = {}
for ruta in glob.glob(os.path.join(ENTRADA, "**", "*.csv"), recursive=True):
    try:
        t = pd.read_csv(ruta)
    except Exception as e:
        csvs[os.path.relpath(ruta, ENTRADA)] = {"error": str(e)[:200]}
        continue
    info = {"filas": len(t), "columnas": list(t.columns),
            "ejemplo": t.head(3).astype(str).to_dict(orient="records")}
    # columnas categóricas (pocas categorías): probablemente etiquetas o particiones
    cat = {}
    for c in t.columns:
        if t[c].nunique(dropna=False) <= 12:
            cat[c] = t[c].astype(str).value_counts(dropna=False).to_dict()
    info["columnas_categoricas"] = cat
    # combinación de las dos primeras columnas categóricas (p. ej. partición x clase)
    claves = list(cat)[:3]
    if len(claves) >= 2:
        info["cruce"] = {" | ".join(map(str, k)): int(n)
                         for k, n in t.groupby(claves, dropna=False).size().items()}
    csvs[os.path.relpath(ruta, ENTRADA)] = info
resumen["csv"] = csvs


# ---------------------------------------------------------------- 4. Hashes
def md5(ruta):
    h = hashlib.md5()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def dhash_bits(ruta):
    """dHash: compara cada píxel con su vecino de la derecha en una versión 17x16 en grises."""
    with Image.open(ruta) as im:
        im = im.convert("L").resize((HASH_SIZE + 1, HASH_SIZE), Image.Resampling.LANCZOS)
        a = np.asarray(im, dtype=np.int16)
    return np.packbits((a[:, 1:] > a[:, :-1]).flatten())   # 32 bytes


md5s, hashes, validos, errores = [], [], [], []
for i, ruta in enumerate(df["ruta"]):
    try:
        md5s.append(md5(ruta))
        hashes.append(dhash_bits(ruta))
        validos.append(i)
    except Exception as e:
        errores.append({"ruta": os.path.relpath(ruta, ENTRADA), "error": str(e)[:120]})
    if i % 2000 == 0:
        print(f"hash {i}/{len(df)}  ({time.time() - T0:.0f}s)", flush=True)

df = df.iloc[validos].reset_index(drop=True)
df["md5"] = md5s
H = np.stack(hashes)                      # (N, 32) uint8
resumen["imagenes_ilegibles"] = errores[:50]

# Duplicados exactos
grupos_md5 = df.groupby("md5")
dup_exactos = [g for _, g in grupos_md5 if len(g) > 1]
resumen["duplicados_exactos"] = {
    "grupos": len(dup_exactos),
    "imagenes_involucradas": int(sum(len(g) for g in dup_exactos)),
    "entre_fuentes": int(sum(g["fuente"].nunique() > 1 for g in dup_exactos)),
    "ejemplos": [list(g["ruta"].map(lambda p: os.path.relpath(p, ENTRADA)))[:4]
                 for g in dup_exactos[:10]],
}

# Casi duplicados: distancia de Hamming entre todos los pares (por bloques)
POP = np.array([bin(x).count("1") for x in range(256)], dtype=np.uint8)
N = len(H)
fuentes = df["fuente"].to_numpy()
pares = []
min_dist = np.full(N, 999, dtype=np.int16)
min_dist_otra_fuente = np.full(N, 999, dtype=np.int16)
BLOQUE = 256
for ini in range(0, N, BLOQUE):
    fin = min(ini + BLOQUE, N)
    d = POP[np.bitwise_xor(H[ini:fin, None, :], H[None, :, :])].sum(axis=2, dtype=np.int16)
    for k in range(fin - ini):
        d[k, ini + k] = 999                # ignorar la imagen consigo misma
    min_dist[ini:fin] = d.min(axis=1)
    otra = fuentes[ini:fin, None] != fuentes[None, :]
    min_dist_otra_fuente[ini:fin] = np.where(otra, d, 999).min(axis=1)
    fil, col = np.nonzero(d <= max(UMBRALES))
    for a, b in zip(fil + ini, col):
        if a < b:
            pares.append((a, b, int(d[a - ini, b])))
print(f"comparación terminada ({time.time() - T0:.0f}s), pares candidatos: {len(pares)}", flush=True)

def categoria(a, b):
    return " vs ".join(sorted([fuentes[a], fuentes[b]]))

conteo = defaultdict(Counter)
for a, b, dist in pares:
    for u in UMBRALES:
        if dist <= u:
            conteo[f"<= {u}"][categoria(a, b)] += 1
resumen["casi_duplicados_por_umbral"] = {k: dict(v) for k, v in conteo.items()}
resumen["distancia_minima_al_vecino"] = {
    "percentiles_misma_o_cualquier_fuente": {p: int(np.percentile(min_dist, p)) for p in (1, 5, 25, 50)},
    "percentiles_otra_fuente": {p: int(np.percentile(min_dist_otra_fuente, p)) for p in (1, 5, 25, 50)},
}

pares_df = pd.DataFrame(
    [{"img_a": os.path.relpath(df.ruta[a], ENTRADA), "fuente_a": fuentes[a],
      "img_b": os.path.relpath(df.ruta[b], ENTRADA), "fuente_b": fuentes[b], "distancia": dist}
     for a, b, dist in pares]).sort_values("distancia") if pares else pd.DataFrame()
pares_df.head(MAX_PARES_CSV).to_csv(os.path.join(SALIDA, "pares_cercanos.csv"), index=False)


# ---------------------------------------------------------------- 5. Figura de revisión
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    entre = pares_df[pares_df["fuente_a"] != pares_df["fuente_b"]].head(6) if len(pares_df) else []
    muestra = entre if len(entre) else (pares_df.head(6) if len(pares_df) else [])
    if len(muestra):
        fig, ejes = plt.subplots(len(muestra), 2, figsize=(6, 3 * len(muestra)))
        ejes = np.atleast_2d(ejes)
        for fila, (_, p) in enumerate(muestra.iterrows()):
            for col, (img, src) in enumerate([(p.img_a, p.fuente_a), (p.img_b, p.fuente_b)]):
                with Image.open(os.path.join(ENTRADA, img)) as im:
                    ejes[fila, col].imshow(im.convert("L"), cmap="gray")
                ejes[fila, col].set_title(f"{src} · d={p.distancia}", fontsize=8)
                ejes[fila, col].axis("off")
        plt.tight_layout()
        plt.savefig(os.path.join(SALIDA, "pares_cercanos.png"), dpi=80)
except Exception as e:
    resumen["figura_error"] = str(e)[:200]


# ---------------------------------------------------------------- 6. Guardar
resumen["tiempo_s"] = round(time.time() - T0, 1)
with open(os.path.join(SALIDA, "resumen.json"), "w", encoding="utf-8") as f:
    json.dump(resumen, f, ensure_ascii=False, indent=2, default=str)
print(json.dumps({k: resumen[k] for k in ("imagenes_por_fuente", "duplicados_exactos",
                                          "casi_duplicados_por_umbral", "tiempo_s")},
                 ensure_ascii=False, indent=2, default=str))
