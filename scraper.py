#!/usr/bin/env python3
"""
Descarga los datos abiertos de la Plataforma de Contratación del Sector Público
(PLACSP) y extrae los contratos de un ayuntamiento concreto.

Fuentes (Ministerio de Hacienda, datos abiertos):
  - Licitaciones (sin contratos menores): sindicacion_643
  - Contratos menores:                    sindicacion_1143

Formato: ficheros ATOM con CODICE. Años anteriores -> un ZIP por año;
año en curso -> un ZIP por mes; mes en curso -> ATOM "vivo" encadenado (rel=next).

Uso:
  python scraper.py --desde 2024 --hasta 2026
  python scraper.py --desde 2026-10            # solo desde octubre de 2026
  python scraper.py --local tests/ejemplo.zip  # probar con un fichero local
"""
import argparse
import datetime as dt
import io
import json
import os
import sys
import time
import unicodedata
import zipfile
from pathlib import Path

import requests
from lxml import etree

BASE = "https://contrataciondelsectorpublico.gob.es/sindicacion"
FUENTES = {
    "licitaciones": (f"{BASE}/sindicacion_643", "licitacionesPerfilesContratanteCompleto3"),
    "menores": (f"{BASE}/sindicacion_1143", "contratosMenoresPerfilesContratantes"),
}
ATOM = "{http://www.w3.org/2005/Atom}"
CACHE = Path("cache")
SALIDA = Path("datos/contratos.json")

TIPOS = {"1": "Suministros", "2": "Servicios", "3": "Obras", "21": "Gestión de servicios públicos",
         "22": "Concesión de servicios", "31": "Concesión de obras públicas", "32": "Concesión de obras",
         "40": "Colaboración público-privada", "7": "Administrativo especial", "8": "Privado",
         "50": "Patrimonial", "999": "Otros"}
PROCEDIMIENTOS = {"1": "Abierto", "2": "Restringido", "3": "Negociado sin publicidad",
                  "4": "Negociado con publicidad", "5": "Diálogo competitivo", "6": "Contrato menor",
                  "7": "Derivado de acuerdo marco", "8": "Concurso de proyectos",
                  "9": "Abierto simplificado", "10": "Asociación para la innovación",
                  "11": "Derivado de asociación para la innovación",
                  "12": "Basado en sistema dinámico de adquisición", "13": "Licitación con negociación",
                  "100": "Normas internas", "999": "Otros"}
ESTADOS = {"PRE": "Anuncio previo", "PUB": "En plazo", "EV": "Pendiente de adjudicación",
           "ADJ": "Adjudicada", "RES": "Resuelta", "ANUL": "Anulada"}


# ---------- utilidades XML (por nombre local, para no depender de los namespaces) ----------
def _xp(path):
    return "./" + "/".join(f"*[local-name()='{p}']" for p in path.split("/"))

def todos(el, path):
    return el.xpath(_xp(path))

def texto(el, path):
    r = todos(el, path)
    return r[0].text.strip() if r and r[0].text else None

def numero(el, path):
    t = texto(el, path)
    try:
        return float(t) if t is not None else None
    except ValueError:
        return None

def normaliza(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return " ".join(s.lower().split())


# ---------- parseo de una entrada ----------
def parsea_entrada(entry, fuente):
    cfs = todos(entry, "ContractFolderStatus")
    if not cfs:
        return None
    c = cfs[0]
    lcp = todos(c, "LocatedContractingParty")
    lcp = lcp[0] if lcp else None
    # Solo PartyName/Name (órgano y su jerarquía ParentLocatedParty). No usar .//Name a secas:
    # recogería también Contact/Name (nombre de una persona) y Country/Name ("España").
    nombres_organo = [n.text.strip() for n in lcp.xpath(".//*[local-name()='PartyName']/*[local-name()='Name']")
                      if n.text and n.text.strip()] if lcp is not None else []
    nif_organo = None
    if lcp is not None:
        for i in lcp.xpath(".//*[local-name()='PartyIdentification']/*[local-name()='ID']"):
            if i.get("schemeName") == "NIF":
                nif_organo = (i.text or "").strip()
                break

    tipo = texto(c, "ProcurementProject/TypeCode")
    proc = texto(c, "TenderingProcess/ProcedureCode")
    estado = texto(c, "ContractFolderStatusCode")
    link = entry.find(f"{ATOM}link")

    adjudicaciones = []
    for tr in todos(c, "TenderResult"):
        ganador = todos(tr, "WinningParty")
        g = ganador[0] if ganador else None
        nif = None
        if g is not None:
            for i in todos(g, "PartyIdentification/ID"):
                nif = (i.text or "").strip() or nif
        adjudicaciones.append({
            "lote": texto(tr, "AwardedTenderedProject/ProcurementProjectLotID"),
            "adjudicatario": texto(g, "PartyName/Name") if g is not None else None,
            "nif_adjudicatario": nif,
            "importe_sin_iva": numero(tr, "AwardedTenderedProject/LegalMonetaryTotal/TaxExclusiveAmount"),
            "importe_con_iva": numero(tr, "AwardedTenderedProject/LegalMonetaryTotal/PayableAmount"),
            "fecha": texto(tr, "AwardDate"),
            "ofertas_recibidas": numero(tr, "ReceivedTenderQuantity"),
        })

    return {
        "id": (entry.findtext(f"{ATOM}id") or "").strip(),
        "actualizado": (entry.findtext(f"{ATOM}updated") or "").strip(),
        "enlace": link.get("href") if link is not None else None,
        "fuente": fuente,
        "expediente": texto(c, "ContractFolderID"),
        "objeto": texto(c, "ProcurementProject/Name") or (entry.findtext(f"{ATOM}title") or "").strip(),
        "organo": nombres_organo[0] if nombres_organo else None,
        "organos_jerarquia": nombres_organo,
        "nif_organo": nif_organo,
        "estado": ESTADOS.get(estado, estado),
        "tipo": TIPOS.get(tipo, tipo),
        "procedimiento": "Contrato menor" if fuente == "menores" and not proc else PROCEDIMIENTOS.get(proc, proc),
        "presupuesto_sin_iva": numero(c, "ProcurementProject/BudgetAmount/TaxExclusiveAmount"),
        "valor_estimado": numero(c, "ProcurementProject/BudgetAmount/EstimatedOverallContractAmount"),
        "cpv": [x.text for x in c.xpath(".//*[local-name()='ItemClassificationCode']") if x.text],
        "adjudicaciones": adjudicaciones,
    }


def es_del_municipio(reg, municipio_norm):
    return any(municipio_norm in normaliza(n) for n in reg["organos_jerarquia"])


def parsea_atom(fichero_bytes, fuente, municipio_norm, encontrados, borrados):
    """Lee un .atom en streaming y guarda las entradas del municipio."""
    siguiente = None
    for ev, el in etree.iterparse(io.BytesIO(fichero_bytes), events=("end",), recover=True, huge_tree=True):
        tag = el.tag if isinstance(el.tag, str) else ""
        if tag == f"{ATOM}entry":
            reg = parsea_entrada(el, fuente)
            if reg and es_del_municipio(reg, municipio_norm):
                prev = encontrados.get(reg["id"])
                if prev is None or reg["actualizado"] >= prev["actualizado"]:
                    encontrados[reg["id"]] = reg
            el.clear()
        elif tag.endswith("deleted-entry"):
            borrados.add(el.get("ref"))
            el.clear()
        elif tag == f"{ATOM}link" and el.get("rel") == "next":
            siguiente = el.get("href")
    return siguiente


# ---------- descargas ----------
def descarga(url, sesion):
    CACHE.mkdir(exist_ok=True)
    destino = CACHE / url.rsplit("/", 1)[-1]
    if destino.exists() and destino.suffix == ".zip":
        return destino
    print(f"  descargando {url}", file=sys.stderr)
    if destino.suffix != ".zip":  # ATOM vivo: pequeño, no se cachea
        for intento in range(5):
            try:
                r = sesion.get(url, timeout=600)
                if r.status_code == 404:
                    print("    (no existe, se omite)", file=sys.stderr)
                    return None
                r.raise_for_status()
                return r.content
            except requests.exceptions.RequestException as e:
                if intento == 4:
                    raise
                print(f"    fallo ({e.__class__.__name__}), reintento {intento + 1}", file=sys.stderr)
                time.sleep(10 * (intento + 1))
    # ZIP grande: se escribe en .part y se reanuda con Range si la conexión se corta
    parcial = destino.with_suffix(".zip.part")
    for intento in range(10):
        ya = parcial.stat().st_size if parcial.exists() else 0
        cab = {"Range": f"bytes={ya}-"} if ya else {}
        try:
            with sesion.get(url, headers=cab, stream=True, timeout=(30, 300)) as r:
                if r.status_code == 404:
                    print("    (no existe, se omite)", file=sys.stderr)
                    return None
                if r.status_code == 416:  # ya estaba completo
                    break
                r.raise_for_status()
                modo = "ab" if ya and r.status_code == 206 else "wb"
                with open(parcial, modo) as fh:
                    for trozo in r.iter_content(1 << 20):
                        fh.write(trozo)
            break
        except requests.exceptions.RequestException as e:
            if intento == 9:
                raise
            print(f"    corte ({e.__class__.__name__}), reanudando (intento {intento + 1})", file=sys.stderr)
            time.sleep(10 * (intento + 1))
    if not zipfile.is_zipfile(parcial):
        parcial.unlink()
        raise RuntimeError(f"{url}: el fichero descargado no es un ZIP válido")
    parcial.rename(destino)
    return destino


def procesa_zip(datos, fuente, municipio_norm, encontrados, borrados):
    """datos: ruta al ZIP (se lee desde disco) o sus bytes."""
    with zipfile.ZipFile(datos if isinstance(datos, Path) else io.BytesIO(datos)) as z:
        for nombre in sorted(z.namelist()):
            if nombre.endswith(".atom"):
                parsea_atom(z.read(nombre), fuente, municipio_norm, encontrados, borrados)


def periodos(desde, hasta, hoy):
    """Devuelve la lista de ficheros a pedir: ('zip', 'AAAA'), ('zip', 'AAAAMM') o ('vivo', None)."""
    a0, m0 = desde
    a1, m1 = hasta
    out = []
    for a in range(a0, a1 + 1):
        if a < hoy.year:
            out.append(("zip", f"{a}"))
        elif a == hoy.year:
            for m in range(m0 if a == a0 else 1, (m1 if a == a1 else 12) + 1):
                if m < hoy.month:
                    out.append(("zip", f"{a}{m:02d}"))
                elif m == hoy.month:
                    out.append(("vivo", None))
    return out


def meses_de(clase, sufijo, hoy):
    """Meses (AAAA-MM) que cubre un fichero: año completo, un mes o el mes en curso."""
    if clase == "vivo":
        return [f"{hoy.year}-{hoy.month:02d}"]
    if len(sufijo) == 4:
        return [f"{sufijo}-{m:02d}" for m in range(1, 13)]
    return [f"{sufijo[:4]}-{sufijo[4:]}"]


def lee_fecha(s, fin=False):
    partes = s.split("-")
    a = int(partes[0])
    m = int(partes[1]) if len(partes) > 1 else (12 if fin else 1)
    return a, m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--municipio", default="Callosa de Segura")
    ap.add_argument("--desde", default=str(dt.date.today().year - 1), help="AAAA o AAAA-MM")
    ap.add_argument("--hasta", default=str(dt.date.today().year), help="AAAA o AAAA-MM")
    ap.add_argument("--fuentes", default="licitaciones,menores")
    ap.add_argument("--local", nargs="*", help="ZIP o ATOM locales (para pruebas)")
    ap.add_argument("--max-vivo", type=int, default=200, help="máx. páginas del ATOM vivo")
    args = ap.parse_args()

    municipio_norm = normaliza(args.municipio)
    encontrados, borrados = {}, set()
    cobertura = {}  # fuente -> meses (AAAA-MM) ya procesados

    # Mezcla con lo que ya hubiera (actualización incremental)
    if SALIDA.exists():
        previo = json.loads(SALIDA.read_text(encoding="utf-8"))
        for r in previo["contratos"]:
            encontrados[r["id"]] = r
        cobertura = {k: set(v) for k, v in previo.get("cobertura", {}).items()}

    if args.local:
        for f in args.local:
            datos = Path(f).read_bytes()
            fuente = "menores" if "menores" in f.lower() else "licitaciones"
            if f.endswith(".zip"):
                procesa_zip(datos, fuente, municipio_norm, encontrados, borrados)
            else:
                parsea_atom(datos, fuente, municipio_norm, encontrados, borrados)
    else:
        sesion = requests.Session()
        sesion.headers["User-Agent"] = "vigila-callosa (proyecto ciudadano de transparencia)"
        hoy = dt.date.today()
        lista = periodos(lee_fecha(args.desde), lee_fecha(args.hasta, fin=True), hoy)
        for fuente in args.fuentes.split(","):
            base, prefijo = FUENTES[fuente]
            print(f"[{fuente}]", file=sys.stderr)
            for clase, sufijo in lista:
                if clase == "zip":
                    datos = descarga(f"{base}/{prefijo}_{sufijo}.zip", sesion)
                    if datos:
                        procesa_zip(datos, fuente, municipio_norm, encontrados, borrados)
                        cobertura.setdefault(fuente, set()).update(meses_de(clase, sufijo, hoy))
                else:  # mes en curso: ATOM vivo, seguimos rel=next hasta salir del mes
                    url, paginas = f"{base}/{prefijo}.atom", 0
                    inicio_mes = hoy.replace(day=1).isoformat()
                    while url and paginas < args.max_vivo:
                        datos = descarga(url, sesion)
                        if not datos:
                            break
                        url = parsea_atom(datos, fuente, municipio_norm, encontrados, borrados)
                        paginas += 1
                        # el ATOM vivo va de más reciente a más antiguo
                        ultimo = etree.fromstring(datos).xpath("(//*[local-name()='entry'])[last()]/*[local-name()='updated']/text()")
                        if ultimo and ultimo[0][:10] < inicio_mes:
                            break
                    if paginas:
                        cobertura.setdefault(fuente, set()).update(meses_de(clase, sufijo, hoy))

    for ref in borrados:
        encontrados.pop(ref, None)

    contratos = sorted(encontrados.values(), key=lambda r: r["actualizado"], reverse=True)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps({
        "municipio": args.municipio,
        "generado": dt.datetime.now().isoformat(timespec="seconds"),
        "fuente": "Plataforma de Contratación del Sector Público (datos abiertos, Ministerio de Hacienda)",
        "cobertura": {k: sorted(v) for k, v in sorted(cobertura.items())},
        "contratos": contratos,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(contratos)} contratos guardados en {SALIDA}", file=sys.stderr)


if __name__ == "__main__":
    main()
