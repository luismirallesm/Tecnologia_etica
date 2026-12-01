# Vigila Callosa: contratos del Ayuntamiento de Callosa de Segura

Web ciudadana que recoge los contratos públicos del Ayuntamiento de Callosa de Segura y señala patrones que merece la pena revisar.

**Fuente:** datos abiertos de la Plataforma de Contratación del Sector Público (Ministerio de Hacienda), donde el Ayuntamiento tiene su perfil del contratante. Se usan dos conjuntos:
- Licitaciones sin contratos menores (`sindicacion_643`)
- Contratos menores (`sindicacion_1143`)

## Cómo se usa

```bash
pip install -r requirements.txt
python scraper.py --desde 2024 --hasta 2026   # descarga y filtra (crea datos/contratos.json)
python analizar.py                             # indicadores y señales (crea datos/resumen.json)
python -m http.server                          # abre http://localhost:8000
```

- **La primera descarga es pesada.** Los años cerrados vienen en un ZIP anual de toda España (cientos de MB o más). Se guardan en `cache/` para no volver a bajarlos. Si quieres ir rápido, empieza por un año: `--desde 2026`.
- **Otro municipio:** `--municipio "Orihuela"`. Se filtra por el nombre del órgano de contratación.
- **Prueba sin internet:** `python tests/genera_ejemplo.py` y después `python scraper.py --local tests/licitaciones_ejemplo.zip tests/menores_ejemplo.zip`. Son datos ficticios: borra `datos/` antes de publicar.

## Publicarlo gratis (GitHub Pages)

1. Sube la carpeta a un repositorio de GitHub, incluida la carpeta `datos/` ya generada.
2. Ve a Settings → Pages → Deploy from branch → `main` / root.
3. El workflow `.github/workflows/actualizar.yml` se ejecuta el día 3 de cada mes: descarga los dos últimos meses, rehace el análisis y hace commit. También puedes lanzarlo a mano desde la pestaña Actions.
4. Para rellenar meses antiguos, lánzalo a mano (Actions → Actualizar contratos → Run workflow) indicando **Desde** y **Hasta** (por ejemplo `2026-01` y `2026-09`, o `2025` y `2025`). Cada mes de licitaciones tarda unos 6 minutos en GitHub; un año entero, más de una hora. Lo nuevo se suma a lo que ya hay.
5. La web avisa de qué meses faltan de cada fuente (`cobertura` en `datos/contratos.json`).

## Señales que calcula

| Señal | Qué mira |
|---|---|
| Menor cerca del límite | Contrato menor con un importe del 90 % o más del máximo legal (15.000 € en servicios y suministros, 40.000 € en obras, sin IVA) |
| Menores repetidos a la misma empresa | Varios contratos menores del mismo tipo, a la misma empresa y en el mismo año, que juntos superan el límite |
| Una sola oferta | Licitaciones a las que solo se presentó una empresa |
| Negociado sin publicidad | Procedimientos sin anuncio público previo |
| Concentración | Una empresa que se lleva más del 20 % del importe del periodo |

**Son patrones, no pruebas.** Hay explicaciones legítimas para casi todos: contratos de objeto distinto, urgencias, mercados con pocas empresas… Antes de afirmar nada en público, abre el expediente (cada fila enlaza al oficial). Puedes pedir información al Ayuntamiento o por el Portal de Transparencia. Y no publiques datos personales que no estén ya en la fuente.

## Limitaciones conocidas

- Solo aparece lo que el Ayuntamiento publica en la Plataforma. Si faltan contratos menores, eso también es un dato.
- Los códigos de procedimiento y tipo se traducen según el estándar CODICE. Si ves un número sin traducir, añádelo a los diccionarios de `scraper.py`.
- La Plataforma ha tenido incidencias puntuales con sus ficheros de datos abiertos. Si un mes sale vacío, vuelve a intentarlo más tarde.
