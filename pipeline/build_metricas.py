#!/usr/bin/env python3
"""Arma dashboard/metricas.json a partir de las pestañas «Metricas redes» y «Episodios»
de la planilla «ESER · Radar de Entrevistados».

Uso:
    python3 pipeline/build_metricas.py metricas_redes.csv episodios.csv [--out dashboard/metricas.json]

Los CSV son la exportación de cada pestaña (Archivo > Descargar > CSV, o lo que lee la
tarea programada con el conector de Sheets). La primera fila es el encabezado; el orden de
las columnas no importa, se buscan por nombre.
"""
import csv
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def key(s):
    s = unicodedata.normalize("NFD", (s or "").strip().lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def num(v):
    v = str(v or "").strip().replace(" ", "").replace(" ", "")
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", v):  # 30.500 / 30,500 -> 30500
        v = re.sub(r"[.,]", "", v)
    if not v:
        return None
    mult = 1
    low = v.lower()
    if low.endswith("k"):
        mult, v = 1_000, v[:-1]
    elif low.endswith("m"):
        mult, v = 1_000_000, v[:-1]
    v = v.replace(",", ".")
    try:
        return round(float(v) * mult)
    except ValueError:
        return None


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        head = [key(h) for h in next(r)]
        for row in r:
            if not any(c.strip() for c in row):
                continue
            yield {head[i]: (row[i].strip() if i < len(row) else "") for i in range(len(head))}


def col(d, *names):
    for n in names:
        if key(n) in d and d[key(n)] != "":
            return d[key(n)]
    return ""


def build(met_csv, epi_csv):
    cuentas = {}
    last = ""
    for d in rows(met_csv):
        f = col(d, "Fecha")
        k = (col(d, "Cuenta"), col(d, "Plataforma"))
        a = cuentas.setdefault(k, {
            "cuenta": k[0], "plataforma": k[1], "unidad": col(d, "Unidad"),
            "handle": col(d, "Handle"), "url": col(d, "URL"), "serie": []})
        a["handle"] = col(d, "Handle") or a["handle"]
        a["url"] = col(d, "URL") or a["url"]
        p = {"f": f, "seg": num(col(d, "Seguidores")), "pub": num(col(d, "Publicaciones")),
             "alc": num(col(d, "Alcance 28d")), "vis": num(col(d, "Visualizaciones 28d")),
             "int": num(col(d, "Interacciones 28d")), "hrs": num(col(d, "Horas vistas 28d (YT)"))}
        if p["seg"] is not None:
            a["serie"].append(p)
            last = max(last, f)
    for a in cuentas.values():
        a["serie"].sort(key=lambda p: p["f"])

    episodios = []
    for d in rows(epi_csv):
        episodios.append({
            "n": col(d, "Invitado"), "donde": col(d, "Grabado en"), "drive": col(d, "Material (Drive)"),
            "estado": col(d, "Estado produccion") or "A confirmar", "fpub": col(d, "Fecha publicacion"),
            "yt": col(d, "YouTube"), "ig": col(d, "Instagram"), "sp": col(d, "Spotify"), "tt": col(d, "TikTok"),
            "m": {k: v for k, v in {
                "vyt": num(col(d, "Vistas YT")), "lyt": num(col(d, "Likes YT")), "cyt": num(col(d, "Comentarios YT")),
                "vig": num(col(d, "Vistas IG")), "lig": num(col(d, "Likes IG")), "shig": num(col(d, "Compartidos IG")),
                "svig": num(col(d, "Guardados IG")), "rsp": num(col(d, "Reproducciones Spotify"))}.items() if v is not None},
            "med": col(d, "Ultima medicion"), "nota": col(d, "Notas")})

    try:
        y, m, dd = (int(x) for x in last.split("-"))
        actualizado = f"{dd} {MESES[m - 1]} {y}"
    except Exception:
        t = date.today()
        actualizado = f"{t.day} {MESES[t.month - 1]} {t.year}"
    return {"actualizado": actualizado, "cuentas": list(cuentas.values()), "episodios": episodios}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path(__file__).resolve().parents[1] / "dashboard" / "metricas.json"
    data = build(sys.argv[1], sys.argv[2])
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK -> {out}  ({len(data['cuentas'])} cuentas, {len(data['episodios'])} episodios)")
