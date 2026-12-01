#!/usr/bin/env python3
"""
Lee datos/contratos.json y genera datos/resumen.json con indicadores y señales a revisar.

IMPORTANTE: las "señales" son patrones estadísticos, NO pruebas de irregularidad.
Cada una debe comprobarse leyendo el expediente.
"""
import argparse
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

ENTRADA = Path("datos/contratos.json")
SALIDA = Path("datos/resumen.json")

# Límites del contrato menor (art. 118 LCSP), importes SIN IVA
LIMITE_MENOR = {"Obras": 40000, "Servicios": 15000, "Suministros": 15000}
CERCA = 0.90  # "cerca del límite" = 90 % o más


def eur(v):
    """Formato español: 39.500,00 €"""
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " €"


def anio(r, adj):
    f = adj.get("fecha") or r.get("actualizado") or ""
    return f[:4] or "¿?"


MESES = "ene feb mar abr may jun jul ago sep oct nov dic".split()
NOMBRE_FUENTE = {"licitaciones": "Licitaciones", "menores": "Contratos menores"}


def _mes(m):
    return f"{MESES[int(m[5:]) - 1]} {m[:4]}"


def _tramos(meses):
    """['2026-01','2026-02','2026-04'] -> 'ene 2026 – feb 2026, abr 2026'"""
    idx = sorted(int(m[:4]) * 12 + int(m[5:]) - 1 for m in meses)
    out, ini = [], None
    for i, v in enumerate(idx):
        ini = v if ini is None else ini
        if i == len(idx) - 1 or idx[i + 1] != v + 1:
            a, b = (f"{x // 12}-{x % 12 + 1:02d}" for x in (ini, v))
            out.append(_mes(a) if a == b else f"{_mes(a)} – {_mes(b)}")
            ini = None
    return ", ".join(out)


def texto_cobertura(cob):
    """Describe qué meses hay de cada fuente. Devuelve None si no hay huecos."""
    if not cob:
        return None
    todos = sorted({m for v in cob.values() for m in v})
    ini = todos[0]
    fin = max(todos[-1], date.today().strftime("%Y-%m"))  # hasta hoy: lo que falte al final también cuenta
    esperado = set()
    a, m = int(ini[:4]), int(ini[5:])
    while f"{a}-{m:02d}" <= fin:
        esperado.add(f"{a}-{m:02d}")
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    partes, completo = [], True
    for f, nombre in NOMBRE_FUENTE.items():
        meses = set(cob.get(f, []))
        if meses >= esperado:
            continue
        completo = False
        partes.append(f"{nombre}: " + (_tramos(meses) if meses else "aún sin datos") + ".")
    if completo:
        return None
    return " ".join(partes) + " Los meses que faltan se irán añadiendo."


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cobertura", help="texto que explica qué periodo y fuentes cubren los datos")
    args = ap.parse_args()
    datos = json.loads(ENTRADA.read_text(encoding="utf-8"))
    contratos = datos["contratos"]

    filas = []  # una fila por adjudicación (lote)
    for r in contratos:
        for adj in r["adjudicaciones"] or [{}]:
            filas.append({**{k: r[k] for k in ("id", "expediente", "objeto", "tipo", "procedimiento",
                                                "estado", "enlace", "fuente")},
                          **adj, "anio": anio(r, adj)})

    con_importe = [f for f in filas if f.get("importe_sin_iva")]

    # --- totales por año
    por_anio = defaultdict(lambda: {"n": 0, "importe": 0.0, "menores_n": 0, "menores_importe": 0.0})
    for f in con_importe:
        a = por_anio[f["anio"]]
        a["n"] += 1
        a["importe"] += f["importe_sin_iva"]
        if f["procedimiento"] == "Contrato menor":
            a["menores_n"] += 1
            a["menores_importe"] += f["importe_sin_iva"]

    # --- ranking de adjudicatarios
    emp = defaultdict(lambda: {"nombre": None, "n": 0, "importe": 0.0, "menores": 0})
    for f in con_importe:
        clave = f.get("nif_adjudicatario") or f.get("adjudicatario")
        if not clave:
            continue
        e = emp[clave]
        e["nombre"] = f.get("adjudicatario") or e["nombre"]
        e["n"] += 1
        e["importe"] += f["importe_sin_iva"]
        e["menores"] += f["procedimiento"] == "Contrato menor"
    ranking = sorted(({"nif": k, **v} for k, v in emp.items()), key=lambda x: -x["importe"])
    total = sum(f["importe_sin_iva"] for f in con_importe) or 1
    for e in ranking:
        e["cuota"] = round(e["importe"] / total, 4)

    senales = []

    # 1) Menores justo por debajo del límite
    for f in con_importe:
        lim = LIMITE_MENOR.get(f["tipo"])
        if f["procedimiento"] == "Contrato menor" and lim and CERCA * lim <= f["importe_sin_iva"] < lim:
            senales.append({"tipo": "Menor cerca del límite", "nivel": "bajo", "fila": f,
                            "detalle": f"{eur(f['importe_sin_iva'])} de un máximo de {eur(lim)} ({f['tipo'].lower()})"})

    # 2) Misma empresa, mismo tipo y año: varios menores que juntos superan el límite
    grupos = defaultdict(list)
    for f in con_importe:
        if f["procedimiento"] == "Contrato menor" and f["tipo"] in LIMITE_MENOR:
            clave = f.get("nif_adjudicatario") or f.get("adjudicatario")
            if clave:
                grupos[(clave, f["tipo"], f["anio"])].append(f)
    for (clave, tipo, a), fs in grupos.items():
        suma = sum(x["importe_sin_iva"] for x in fs)
        if len(fs) >= 2 and suma > LIMITE_MENOR[tipo]:
            senales.append({"tipo": "Menores repetidos a la misma empresa", "nivel": "medio",
                            "empresa": fs[0].get("adjudicatario"), "nif": clave, "anio": a,
                            "detalle": f"{len(fs)} contratos menores de {tipo.lower()} en {a} que suman "
                                       f"{eur(suma)} (límite individual {eur(LIMITE_MENOR[tipo])})",
                            "contratos": [{"expediente": x["expediente"], "objeto": x["objeto"],
                                           "importe": x["importe_sin_iva"], "enlace": x["enlace"]} for x in fs]})

    # 3) Licitaciones con una única oferta
    for f in con_importe:
        if f["procedimiento"] != "Contrato menor" and f.get("ofertas_recibidas") == 1:
            senales.append({"tipo": "Una sola oferta", "nivel": "medio", "fila": f,
                            "detalle": f"Solo se presentó 1 empresa ({f['procedimiento']})"})

    # 4) Procedimientos sin publicidad
    for f in con_importe:
        if f["procedimiento"] == "Negociado sin publicidad":
            senales.append({"tipo": "Negociado sin publicidad", "nivel": "bajo", "fila": f,
                            "detalle": "Procedimiento sin anuncio público previo; comprobar la causa legal"})

    # 5) Concentración: una empresa con más del 20 % del importe total
    for e in ranking:
        if e["cuota"] > 0.20:
            senales.append({"tipo": "Concentración en una empresa", "nivel": "medio",
                            "empresa": e["nombre"], "nif": e["nif"],
                            "detalle": f"{e['cuota']:.0%} del importe adjudicado del periodo"})

    SALIDA.write_text(json.dumps({
        "municipio": datos["municipio"],
        "generado": datos["generado"],
        "fuente": datos["fuente"],
        "n_contratos": len(contratos),
        "n_adjudicaciones": len(con_importe),
        "importe_total": round(sum(f["importe_sin_iva"] for f in con_importe), 2),
        "por_anio": dict(sorted(por_anio.items())),
        "ranking": ranking[:50],
        "senales": senales,
        "filas": filas,
        "cobertura": args.cobertura or texto_cobertura(datos.get("cobertura")),
        "aviso": "Las señales son patrones a revisar, no pruebas de irregularidad.",
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(filas)} filas, {len(senales)} señales -> {SALIDA}")


if __name__ == "__main__":
    main()
