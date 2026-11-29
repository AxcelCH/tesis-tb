"""Une exportaciones RIS (Scopus/PubMed), etiqueta la búsqueda de origen y quita duplicados por DOI o título."""
import re, sys, json, unicodedata
from collections import OrderedDict

def parse_ris(path):
    recs, cur = [], []
    for line in open(path, encoding="utf-8-sig", errors="replace"):
        line = line.rstrip("\n\r")
        if re.match(r"^[A-Z][A-Z0-9]  - ", line) or line.startswith("ER  -"):
            if line.startswith("ER  -"):
                if cur: recs.append(cur)
                cur = []
            else:
                cur.append([line[:2], line[6:]])
        elif cur and line.strip():
            cur[-1][1] += " " + line.strip()
    return recs

def val(rec, tag):
    return next((v for t, v in rec if t == tag), "")

def norm_title(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", t)

def main(specs, out_ris, out_json):
    unicos, orden, stats = {}, [], {"por_busqueda": {}, "por_base": {}}
    for spec in specs:                       # formato  B1:Scopus:ruta
        bus, base, path = spec.split(":", 2)
        recs = parse_ris(path)
        stats["por_busqueda"][f"{base}-{bus}"] = len(recs)
        stats["por_base"][base] = stats["por_base"].get(base, 0) + len(recs)
        for r in recs:
            doi = val(r, "DO").lower().strip()
            key = ("doi:" + doi) if doi else ("ti:" + norm_title(val(r, "TI")))
            alt = "ti:" + norm_title(val(r, "TI"))
            k = key if key in unicos else (alt if alt in unicos else None)
            if k is None:
                k = key
                unicos[k] = {"rec": r, "busquedas": set(), "bases": set()}
                orden.append(k)
                unicos[alt] = unicos[k]
            unicos[k]["busquedas"].add(bus); unicos[k]["bases"].add(base)
            if not val(unicos[k]["rec"], "AB") and val(r, "AB"):
                unicos[k]["rec"].append(["AB", val(r, "AB")])
    with open(out_ris, "w", encoding="utf-8") as f:
        for k in orden:
            u = unicos[k]
            for t, v in u["rec"]:
                if t == "N1" and (v.startswith("Export Date") or v.startswith("Cited By")):
                    continue
                f.write(f"{t}  - {v}\n")
            f.write(f"N1  - Busqueda: {';'.join(sorted(u['busquedas']))} | Base: {';'.join(sorted(u['bases']))}\n")
            f.write("ER  - \n\n")
    stats["identificados"] = sum(stats["por_base"].values())
    stats["unicos"] = len(orden)
    stats["duplicados_eliminados"] = stats["identificados"] - len(orden)
    stats["sin_resumen"] = sum(1 for k in orden if not val(unicos[k]["rec"], "AB"))
    tipos = {}
    for k in orden:
        t = val(unicos[k]["rec"], "M3") or val(unicos[k]["rec"], "TY")
        tipos[t] = tipos.get(t, 0) + 1
    stats["tipos"] = tipos
    json.dump(stats, open(out_json, "w"), ensure_ascii=False, indent=2)
    print(json.dumps(stats, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main(sys.argv[3:], sys.argv[1], sys.argv[2])
