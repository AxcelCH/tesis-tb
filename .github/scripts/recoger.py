"""Revisa el estado de los experimentos lanzados en Kaggle y descarga sus resultados.

Solo conserva archivos livianos (json, csv, png, txt, log, md) de hasta 5 MB,
para que el repositorio no se llene de pesos de modelos.
"""
import glob
import json
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone

EXT_OK = {".json", ".csv", ".png", ".jpg", ".txt", ".log", ".md", ".yaml", ".yml"}
MAX_BYTES = 5 * 1024 * 1024


def ahora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def estado_kaggle(kernel):
    r = subprocess.run(["kaggle", "kernels", "status", kernel], capture_output=True, text=True)
    txt = (r.stdout + r.stderr).lower()
    for clave, valor in (("complete", "completado"), ("error", "error"),
                         ("cancel", "cancelado"), ("running", "en_curso"), ("queued", "en_curso")):
        if clave in txt:
            return valor, txt.strip()
    return "desconocido", txt.strip()


def descargar(kernel, destino):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["kaggle", "kernels", "output", kernel, "-p", tmp], check=False)
        guardados, omitidos = [], []
        for ruta in glob.glob(os.path.join(tmp, "**", "*"), recursive=True):
            if not os.path.isfile(ruta):
                continue
            rel = os.path.relpath(ruta, tmp)
            ext = os.path.splitext(ruta)[1].lower()
            if ext in EXT_OK and os.path.getsize(ruta) <= MAX_BYTES:
                dst = os.path.join(destino, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(ruta, dst)
                guardados.append(rel)
            else:
                omitidos.append(rel)
        return guardados, omitidos


def cola_log(destino, n=40):
    """Guarda las últimas líneas del log de Kaggle en un archivo corto."""
    logs = glob.glob(os.path.join(destino, "*.log"))
    if not logs:
        return
    with open(logs[0], encoding="utf-8", errors="ignore") as f:
        texto = f.read()
    try:  # el log de Kaggle suele ser una lista JSON de {"data": ...}
        texto = "".join(e.get("data", "") for e in json.loads(texto))
    except Exception:
        pass
    with open(os.path.join(destino, "log_final.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(texto.splitlines()[-n:]))


for archivo in sorted(glob.glob("resultados/*/estado.json")):
    with open(archivo, encoding="utf-8") as f:
        est = json.load(f)
    if est.get("estado") not in ("lanzado", "en_curso"):
        continue
    nuevo, detalle = estado_kaggle(est["kernel"])
    print(f"{est['experimento']}: {nuevo} ({detalle[:120]})")
    est["revisado"] = ahora()
    if nuevo in ("completado", "error", "cancelado"):
        destino = os.path.dirname(archivo)
        guardados, omitidos = descargar(est["kernel"], destino)
        cola_log(destino)
        est.update(estado=nuevo, terminado=ahora(), archivos=guardados, omitidos=omitidos)
    elif nuevo == "en_curso":
        est["estado"] = "en_curso"
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(est, f, ensure_ascii=False, indent=2)
