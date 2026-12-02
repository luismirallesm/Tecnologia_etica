# Consola portátil ESP32-S3 (versión compacta con 18650)

> **Nuevo:** hay una **placa base (PCB)** lista para pedir a PCBWay/JLCPCB, que sustituye a la placa perforada y a casi todo el cableado. Las instrucciones están en [`pcb/README.md`](pcb/README.md).

Consola portátil con **ESP32-S3**, pantalla **TFT 2" GMT020-02M-7P (ST7789, 240×320, con CS)**, batería **18650** y firmware **Retro-Go**.

**Medidas:** 84 × 125 × 21 mm (25 mm en la empuñadura inferior, donde va la batería).

---

## 1. Componentes

### Ya los tienes
| Componente | Notas |
|---|---|
| Pantalla GMT020-02M-7P | 62 × 37 × 5 mm, ST7789, SPI con CS |
| TP4056 de 6 contactos | Con protección de batería (DW01 + 8205) |
| Batería 18650 + portapilas | Portapilas de 75 × 20 × 17 mm |
| Interruptor KCD1-11 | Marco de 15 × 10 mm, cuerpo de 13 × 8 × 9 mm |
| 10 pulsadores 6×6 | De 6 mm de alto |
| Placa perforada y cables | Trozo de **26 × 21 agujeros** (o la PCB de `pcb/`) |

### Lo que falta comprar
| Componente | Notas | Precio aprox. |
|---|---|---|
| **ESP32-S3-DevKitC-1 N16R8** | Con PSRAM. Mejor sin pines soldados (si los trae, córtalos al ras) | 6–8 € |
| **MAX98357A** | Amplificador de sonido I2S | 2 € |
| **Altavoz 28 mm, 8 Ω, 0,5–1 W** | | 1 € |
| **Módulo microSD SPI a 3,3 V** + tarjeta microSD | Pequeño, sin regulador | 1 € + tarjeta |
| **HT7833** + 2 condensadores de 10 µF | Opcional: ver la prueba del apartado 2 | <1 € |
| **2 resistencias de 100 kΩ** | Para medir el nivel de batería | — |
| **Tornillos autorroscantes** | 4× **M2 × 10** (carcasa) + 4× **M2 × 6** (placa de botones) | 1–2 € |
| **Pegamento** | Cianoacrilato o epoxi, para pegar la tapa de la empuñadura | — |
| **Total** | | **≈ 12–16 €** |

---

## 2. Alimentación

```
18650 (+) ──► TP4056 B+        18650 (-) ──► TP4056 B-
TP4056 OUT+ ──► interruptor KCD1 ──► línea "VBAT" (3,0–4,2 V)
TP4056 OUT- ──► GND común

Opción A (si el regulador del DevKit es de baja caída):
   VBAT ──► pin 5V del DevKit
Opción B (más segura):
   VBAT ──► HT7833 VIN,  HT7833 VOUT ──► pin 3V3 del DevKit
   (10 µF de VIN a GND y 10 µF de VOUT a GND)

VBAT ──► VIN del MAX98357A
VBAT ──[100 kΩ]──┬──[100 kΩ]── GND
                 └──► GPIO 1  (nivel de batería)
```

**Prueba para elegir entre A y B:** conecta como en la opción A, pon la pantalla a funcionar y mide el pin 3V3 con la batería a media carga (unos 3,6–3,7 V). Si en el pin 3V3 hay **más de 3,1 V**, usa la opción A. Si no, la B.

⚠️ El USB del DevKit es solo para programarlo, **con el interruptor apagado**. Para cargar se usa el USB-C del TP4056.

---

## 3. Conexiones

La pantalla y la microSD **comparten el bus SPI**, porque la pantalla tiene CS.

| Señal | GPIO | Va a |
|---|---|---|
| SPI SCK | 12 | Pantalla SCL + microSD SCK |
| SPI MOSI | 11 | Pantalla SDA + microSD MOSI |
| SPI MISO | 13 | microSD MISO (la pantalla no lo usa) |
| CS de la pantalla | 10 | Pantalla CS |
| DC de la pantalla | 9 | Pantalla DC |
| RES de la pantalla | 14 | Pantalla RES |
| BLK de la pantalla | 21 | Pantalla BLK (brillo) |
| CS de la microSD | 42 | microSD CS |
| I2S BCLK | 5 | MAX98357A BCLK |
| I2S LRC | 6 | MAX98357A LRC |
| I2S DIN | 7 | MAX98357A DIN |
| Batería | 1 | Divisor de 100k/100k |

La pantalla y la microSD se alimentan de 3V3 y GND.

### Botones (cada uno entre el GPIO y GND)
| Botón | GPIO | | Botón | GPIO |
|---|---|---|---|---|
| Arriba | 4 | | A | 18 |
| Abajo | 8 | | B | 47 |
| Izquierda | 16 | | Start | 39 |
| Derecha | 17 | | Select | 40 |
| Menú | 0 * | | Opción | 15 |

\* Si mantienes **Menú** pulsado al encender, el ESP32 entra en modo de programación.

**Pines libres:** 2 y 41.
**Pines que no se usan a propósito:** 19 y 20 (USB), 26–37 (memoria flash y PSRAM), 38 y 48 (LED RGB del DevKit), 43 y 44 (UART), 3, 45 y 46 (pines de arranque).

---

## 4. Carcasa 3D

### Piezas
| Archivo | Orientación al imprimir | Soportes |
|---|---|---|
| `frontal.stl` | Cara delantera sobre la cama | No |
| `trasera.stl` | Cara trasera (plana) sobre la cama | No |
| `tapa.stl` | Cara plana (la que se pega) sobre la cama | No (hace un puente de 21 mm) |
| `botones.stl` | Cara exterior sobre la cama | No |

Configuración recomendada: PLA o PETG, capa de 0,2 mm (0,12–0,16 mm para los botones), 3 perímetros y 20 % de relleno.

La **tapa** es el abultamiento trasero que cubre la parte de arriba de la 18650. Se pega a la trasera, alineada con su silueta. Tiene agujeros para llegar a los dos tornillos de abajo y una ventana para ver los LED de carga.

### Distribución
- **Franja inferior (empuñadura):** portapilas 18650, apoyado sobre la cara frontal por dentro. Ahí no hay botones; si quieres, se puede grabar un texto (variable `texto`).
- **Mitad frontal:** pantalla arriba en su marco, y placa perforada con los 10 botones atornillada a 4 columnas.
- **Mitad trasera:** DevKit detrás de la pantalla (su USB sale por un lateral), interruptor KCD1 en el borde superior, TP4056 con su USB-C en el otro lateral, amplificador, microSD y altavoz con rejilla.

### Mide y ajusta en `consola.scad` antes de imprimir
| Variable | Qué es |
|---|---|
| `aa_dx`, `aa_dy` | Desplazamiento del área visible respecto al centro del módulo de pantalla. Si no está centrada, mide la distancia del área visible a los bordes de la placa |
| `disp_pins_side` | Lado por el que salen los pines de la pantalla, mirando la consola de frente (1 = derecha, -1 = izquierda) |
| `holder` | Medidas del portapilas **con la celda puesta** |
| `dk` | Medidas reales del DevKit |

Los **pines de la pantalla** tienen que quedar cortos o doblados: detrás de la pantalla solo hay unos 2 mm hasta el DevKit. Suelda los cables directamente.

Con `PIEZA = "colision"` en OpenSCAD compruebas si algún componente choca con la carcasa: si el resultado sale vacío, todo cabe.

### Placa de botones (26 × 21 agujeros)
El agujero (0,0) es la esquina inferior izquierda **mirando la placa desde el lado de los botones**. Posiciones (columna, fila):
- Cruceta: arriba (4,13), abajo (4,7), izquierda (1,10), derecha (7,10)
- A (22,12), B (17,8), Select (9,2), Start (15,2), Menú (2,19), Opción (23,19)
- Agranda a **2,2 mm** los agujeros (0,5), (25,5), (0,15) y (25,15) para los tornillos M2 × 6.

### Montaje
1. Pega el portapilas por dentro de la mitad frontal, en la franja inferior. Usa cinta de doble cara gruesa o pegamento.
2. Coloca la pantalla en su marco (fíjala con un poco de silicona caliente) y atornilla la placa de botones.
3. Pega o fija con cinta de doble cara el DevKit, el TP4056, el amplificador, la microSD y el altavoz en sus marcos de la mitad trasera. Encaja el interruptor KCD1 en su hueco.
4. Haz el cableado y prueba que todo funciona **antes de cerrar**.
5. Cierra con los 4 tornillos M2 × 10 y pega la tapa de la empuñadura.
