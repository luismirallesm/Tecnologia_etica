"""Genera ZIPs de ejemplo con el formato ATOM/CODICE de PLACSP (DATOS FICTICIOS) para probar el scraper."""
import zipfile
from pathlib import Path

CAB = '''<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"
 xmlns:at="http://purl.org/atompub/tombstones/1.0"
 xmlns:cac-place-ext="urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonAggregateComponents-2"
 xmlns:cbc-place-ext="urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonBasicComponents-2"
 xmlns:cac="urn:dgpe:names:draft:codice:schema:xsd:CommonAggregateComponents-2"
 xmlns:cbc="urn:dgpe:names:draft:codice:schema:xsd:CommonBasicComponents-2">
<id>ejemplo</id><title>Ejemplo</title><updated>2026-10-31T00:00:00+01:00</updated>
'''

def entrada(n, organo, ciudad, objeto, tipo, proc, importe, empresa, nif, fecha, ofertas=3, upd="2026-10-01T10:00:00+02:00"):
    return f'''<entry>
<id>https://contrataciondelestado.es/sindicacion/ejemplo/{n}</id>
<link href="https://contrataciondelestado.es/wps/poc?uri=deeplink:detalle_licitacion&amp;idEvl=EJ{n}"/>
<title>{objeto}</title><updated>{upd}</updated>
<cac-place-ext:ContractFolderStatus>
 <cbc:ContractFolderID>{n}/2026</cbc:ContractFolderID>
 <cbc-place-ext:ContractFolderStatusCode>ADJ</cbc-place-ext:ContractFolderStatusCode>
 <cac-place-ext:LocatedContractingParty>
  <cac:Party>
   <cac:PartyIdentification><cbc:ID schemeName="NIF">P0300000X</cbc:ID></cac:PartyIdentification>
   <cac:PartyName><cbc:Name>{organo}</cbc:Name></cac:PartyName>
   <cac:PostalAddress><cbc:CityName>{ciudad}</cbc:CityName></cac:PostalAddress>
  </cac:Party>
 </cac-place-ext:LocatedContractingParty>
 <cac:ProcurementProject>
  <cbc:Name>{objeto}</cbc:Name><cbc:TypeCode>{tipo}</cbc:TypeCode>
  <cac:BudgetAmount><cbc:TaxExclusiveAmount currencyID="EUR">{importe}</cbc:TaxExclusiveAmount></cac:BudgetAmount>
  <cac:RequiredCommodityClassification><cbc:ItemClassificationCode>45000000</cbc:ItemClassificationCode></cac:RequiredCommodityClassification>
 </cac:ProcurementProject>
 <cac:TenderResult>
  <cbc:ResultCode>8</cbc:ResultCode><cbc:AwardDate>{fecha}</cbc:AwardDate>
  <cbc:ReceivedTenderQuantity>{ofertas}</cbc:ReceivedTenderQuantity>
  <cac:WinningParty>
   <cac:PartyIdentification><cbc:ID schemeName="NIF">{nif}</cbc:ID></cac:PartyIdentification>
   <cac:PartyName><cbc:Name>{empresa}</cbc:Name></cac:PartyName>
  </cac:WinningParty>
  <cac:AwardedTenderedProject><cac:LegalMonetaryTotal>
   <cbc:TaxExclusiveAmount currencyID="EUR">{importe}</cbc:TaxExclusiveAmount>
   <cbc:PayableAmount currencyID="EUR">{round(importe*1.21,2)}</cbc:PayableAmount>
  </cac:LegalMonetaryTotal></cac:AwardedTenderedProject>
 </cac:TenderResult>
 <cac:TenderingProcess><cbc:ProcedureCode>{proc}</cbc:ProcedureCode></cac:TenderingProcess>
</cac-place-ext:ContractFolderStatus>
</entry>
'''

CS = "Junta de Gobierno del Ayuntamiento de Callosa de Segura"
lic = [
    entrada(1, CS, "Callosa de Segura", "Servicio de limpieza viaria (EJEMPLO)", 2, 1, 480000, "EMPRESA FICTICIA A SL", "B00000001", "2026-03-10", ofertas=1),
    entrada(2, CS, "Callosa de Segura", "Suministro de luminarias LED (EJEMPLO)", 1, 9, 95000, "EMPRESA FICTICIA B SA", "A00000002", "2026-05-20"),
    entrada(3, "Alcaldía del Ayuntamiento de Callosa d'en Sarrià", "Callosa d'en Sarrià", "Otro municipio (NO debe salir)", 3, 1, 70000, "X SL", "B99999999", "2026-04-01"),
]
men = [
    entrada(10, CS, "Callosa de Segura", "Reparación aceras calle 1 (EJEMPLO)", 3, 6, 39500, "OBRAS FICTICIAS C SL", "B00000003", "2026-02-01"),
    entrada(11, CS, "Callosa de Segura", "Reparación aceras calle 2 (EJEMPLO)", 3, 6, 38900, "OBRAS FICTICIAS C SL", "B00000003", "2026-06-15"),
    entrada(12, CS, "Callosa de Segura", "Material de oficina (EJEMPLO)", 1, 6, 2300, "PAPELERÍA FICTICIA D", "B00000004", "2026-07-01"),
    entrada(13, "Ayuntamiento de Orihuela", "Orihuela", "Otro municipio (NO debe salir)", 2, 6, 14000, "Y SL", "B88888888", "2026-07-01"),
]

out = Path(__file__).parent
for nombre, entradas in [("licitaciones_ejemplo.zip", lic), ("menores_ejemplo.zip", men)]:
    with zipfile.ZipFile(out / nombre, "w") as z:
        z.writestr("pagina1.atom", CAB + "".join(entradas) + "</feed>")
print("ok")
