# Placa base (PCB) de la consola

Placa de doble cara de **78 × 95,5 mm**, que entra en las ofertas de "hasta 100 × 100 mm" de PCBWay y JLCPCB. Sustituye a la placa perforada.

- **Cara delantera:** los 10 pulsadores 6×6.
- **Cara trasera:** el ESP32-S3 DevKitC-1 (pinchado con sus pines, el módulo mirando hacia la tapa), el MAX98357A, el regulador opcional HT7833, los condensadores y el divisor de batería.
- **Con cables cortos a pads etiquetados:** la pantalla (J1, en el borde izquierdo), la microSD (J3), la batería desde el interruptor y el TP4056 (J4), y el altavoz (va al propio MAX98357A).

La pantalla va con cables porque sus pines caen justo detrás del DevKit: si se soldara directamente, no se podría soldar uno de los dos.

| Imagen | Qué es |
|---|---|
| `pcb_frontal.png` | Cara delantera (botones) |
| `pcb_trasera.png` | Cara trasera, vista desde atrás (DevKit y módulos) |

## ⚠️ Antes de pedirla: prueba en papel (5 minutos)

Algunas medidas no las he podido comprobar en un plano oficial. Antes de pagar:

1. Imprime **`plantilla_1a1_frontal.pdf`** y **`plantilla_1a1_trasera.pdf`** al **100 %**, sin "ajustar a página". Comprueba con una regla que el contorno mide 78 mm de ancho.
2. Coloca encima el **DevKit**: sus dos filas de pines tienen que caer sobre las dos filas de 22 círculos. **La distancia entre filas que he usado es de 22,86 mm.** Si la tuya es distinta, cambia `DK_ROW_SPACING` en `generar_pcb.py`.
3. Comprueba que **los números de pin** de la serigrafía trasera (3V3, RST, 4, 5…) coinciden con los que pone tu DevKit.
4. **Pantalla:** se une a J1 con cables, así que su posición no importa. Mejor si sus pines quedan a la izquierda mirando de frente (cables más cortos). Si los tiene al otro lado, gírala 180°; la imagen se gira por software.
5. Comprueba el orden de pines de tu **MAX98357A**: LRC, BCLK, DIN, GAIN, SD, GND, VIN.

Si algo no coincide, dímelo y regenero la placa.

## Cómo pedirla en PCBWay (o JLCPCB)

1. Sube **`consola_gerber.zip`** en "Quick-order PCB" y luego "Add Gerber file".
2. Opciones: 2 capas, 1,6 mm de grosor, el color de máscara que quieras, acabado HASL (con o sin plomo), cobre de 1 oz. El resto, por defecto.
3. Cantidad mínima: 5 placas.

## Montaje

1. **Pulsadores** por la cara delantera.
2. **DevKit** por detrás, con el módulo y los USB mirando hacia fuera (hacia la tapa trasera). El lado de los USB está marcado. Suelda por delante y **corta al ras** lo que sobresalga, porque delante va la pantalla.
3. **Pantalla:** suelda 7 cables finos de unos 4–5 cm entre sus pines y J1 (GND, VCC, SCL, SDA, RES, DC, CS, en el orden de la serigrafía). Si sus pines vienen soldados, puedes cortarlos cortos y soldar ahí los cables. Luego colócala en su marco de la carcasa.
4. **MAX98357A** por detrás, con sus pines en J2; la placa queda colgando hacia los botones.
5. **Alimentación del DevKit (elige una opción):**
   - **Sin regulador externo:** pon un puente de estaño o un cable en **JP1**. La batería va al pin 5V del DevKit.
   - **Con HT7833:** suelda U2, C1 y C2 (10 µF) y **deja JP1 abierto**. Comprueba el patillaje GND-VIN-VOUT de tu modelo.
6. **R1 y R2** (100 kΩ): el divisor para medir la batería.
7. Con cables: microSD → J3 (CS, SCK, MOSI, MISO, 3V3, GND); interruptor/TP4056 → J4 (BAT+, GND); altavoz → bornes del MAX98357A.
8. Atornilla la placa a las columnas de la carcasa con 5 tornillos M2 × 6.

## Conexiones (iguales que en el README principal)

| Señal | GPIO |
|---|---|
| SPI SCK / MOSI / MISO | 12 / 11 / 13 (compartido entre pantalla y microSD) |
| Pantalla CS / DC / RES | 10 / 9 / 14 |
| microSD CS | 42 |
| I2S BCLK / LRC / DIN | 5 / 6 / 7 |
| Batería (divisor) | 1 |
| Arriba / Abajo / Izquierda / Derecha | 4 / 8 / 16 / 17 |
| A / B | 18 / 47 |
| Start / Select | 39 / 40 |
| Menú / Opción | 0 / 15 |

(Esta pantalla no tiene pin BLK, así que la retroiluminación está siempre encendida.)

## Regenerar la placa

```
python3 generar_pcb.py      # coloca componentes  -> consola.kicad_pcb
python3 rutear.py           # rutea pistas + planos de GND -> consola_ruteada.kicad_pcb
python3 costura_gnd.py      # vías de costura de GND + DRC  -> consola_ruteada.kicad_pcb.rpt
./fabricar.sh               # Gerber + taladros -> consola_gerber.zip
```

Requisitos: KiCad 7 y Python con numpy y scipy. Puedes abrir `consola_ruteada.kicad_pcb` en KiCad para revisarla o retocarla a mano.

**Estado del DRC** (`drc_informe.txt`): 0 errores eléctricos (0 pads sin conectar, 0 violaciones de distancia). Solo quedan avisos estéticos de serigrafía y avisos de "biblioteca" porque las huellas se generaron por script.
