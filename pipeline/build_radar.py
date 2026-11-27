#!/usr/bin/env python3
"""Arma dashboard/radar.json desde la pestaña principal de la planilla (export CSV).

Uso: python3 pipeline/build_radar.py radar.csv [--out dashboard/radar.json]
Las columnas se buscan por nombre (Nombre, Pais, Rubro, Estado episodio, ...), así que
agregar columnas nuevas a la planilla no rompe nada.
"""
import csv
import json
import sys
import unicodedata
from datetime import date
from pathlib import Path

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def key(s):
    s = unicodedata.normalize("NFD", (s or "").strip().lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def build(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        head = [key(h) for h in next(r)]
        guests = []
        for row in r:
            d = {head[i]: (row[i].strip() if i < len(row) else "") for i in range(len(head))}
            n = d.get("nombre", "")
            if not n:
                continue
            pr = d.get("prioridad", "")
            prio = "hot" if "🔥" in pr else ("quiet" if "💤" in pr else "watch")
            g = {"n": n, "p": d.get("pais", ""), "r": d.get("rubro", ""),
                 "e": "grab" if "grabado" in key(d.get("estado episodio", "")) else "dossier",
                 "ep": d.get("titulo episodio", ""), "tema": d.get("tema (1 linea)", ""),
                 "hito": d.get("proximo hito", ""), "ult": d.get("ultima actividad detectada", ""),
                 "opo": d.get("oportunidad de amplificacion", ""), "prio": prio}
            try:
                seg = int(float(d.get("seguidores", "") or 0))
            except ValueError:
                seg = 0
            if seg > 0:
                g["seg"] = seg
            if d.get("grabado en"):
                g["donde"] = d["grabado en"]
            guests.append(g)
    t = date.today()
    return {"fecha": f"{t.day} {MESES[t.month - 1]} {t.year}", "guests": guests}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path(__file__).resolve().parents[1] / "dashboard" / "radar.json"
    data = build(sys.argv[1])
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK -> {out}  ({len(data['guests'])} invitados)")
