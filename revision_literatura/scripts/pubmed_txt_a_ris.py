"""Convierte la exportación 'Abstract (text)' de PubMed a RIS."""
import re, sys

def bloques(texto):
    partes = re.split(r"\n\n\n(?=\d+\. )", "\n\n\n" + texto.strip())
    return [p.strip() for p in partes if p.strip()]

def parrafos(b):
    return [re.sub(r"\s*\n\s*", " ", p).strip() for p in re.split(r"\n\s*\n", b) if p.strip()]

def convertir(path):
    recs = []
    for b in bloques(open(path, encoding="utf-8-sig").read()):
        ps = parrafos(b)
        retractado = False
        if re.sub(r"^\d+\.\s*", "", ps[0]).upper().startswith(("RETRACTED ARTICLE", "RETRACTION")):
            retractado = True; ps = [ps[0].split(".")[0] + ". " + ps[1]] + ps[2:]
        cita = re.sub(r"^\d+\.\s*", "", ps[0])
        titulo = ps[1] if len(ps) > 1 else ""
        autores = ps[2] if len(ps) > 2 else ""
        doi = re.search(r"DOI:\s*(\S+)", b); pmid = re.search(r"PMID:\s*(\d+)", b)
        anio = re.search(r"\b(19|20)\d{2}\b", cita)
        revista = cita.split(". ")[0]
        resto = ps[3:]
        omit = ("Author information", "Comment in", "Erratum in", "Retraction in", "Update of",
                "Conflict of interest", "DOI:", "PMID:", "PMCID:", "©", "Copyright", "(#)", "Collaborators")
        abstract = " ".join(p for p in resto if not p.startswith(omit) and not re.match(r"^\(\d+\)", p)
                            and not re.match(r"^(Radiology|J |Front |Nat |Sci |PLoS|BMC|IEEE)[^.]*\d{4}", p))
        tipo = "JOUR"
        if "preprint" in cita.lower(): tipo = "UNPB"
        r = [("TY", tipo), ("TI", titulo)]
        for a in re.sub(r"\(\S*?\)", "", autores).split(","):
            a = a.strip(" .;")
            if a: r.append(("AU", a))
        r += [("PY", anio.group(0) if anio else ""), ("T2", revista)]
        if doi: r.append(("DO", doi.group(1).rstrip(".")))
        if abstract: r.append(("AB", abstract))
        if pmid: r.append(("AN", "PMID:" + pmid.group(1)))
        r.append(("DB", "PubMed"))
        if retractado: r.append(("N1", "RETRACTADO"))
        recs.append(r)
    return recs

def escribir(recs, out):
    with open(out, "w", encoding="utf-8") as f:
        for r in recs:
            for t, v in r:
                if v: f.write(f"{t}  - {v}\n")
            f.write("ER  - \n\n")

if __name__ == "__main__":
    recs = convertir(sys.argv[1]); escribir(recs, sys.argv[2])
    print(sys.argv[2], len(recs), "registros;", sum(1 for r in recs if any(t=="AB" for t,_ in r)), "con resumen")
