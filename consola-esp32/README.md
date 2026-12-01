# Consola portátil ESP32-S3 (tipo Game Boy)

Consola portátil con **ESP32-S3**, pantalla **TFT de 2" (GMT020-02, ST7789, 240×320)** y firmware **Retro-Go** (NES, Game Boy, Game Boy Color, Master System, Game Gear…).

Medidas de la carcasa: **86 × 140 × 26 mm**, sin contar los relieves de agarre traseros, que sobresalen 3 mm.

---

## 1. Lista de componentes

### Lo que ya tienes
| Componente | Notas |
|---|---|
| Pantalla TFT 2" GMT020-02-7P | ST7789, SPI, sin pin CS |
| Cargador TP4056 USB-C | Mejor si es la versión **con protección** (6 contactos: B+, B-, OUT+, OUT-, IN+, IN-) |
| Pulsadores 6×6 mm | Necesitas **10**. Mide su altura total y ajusta `sw_h` en el `.scad` (por defecto 5 mm) |
| Placa perforada | Un trozo de **28 × 26 agujeros** (unos 71 × 66 mm) |
| Cables | Mejor de silicona fina (26–30 AWG) |

### Lo que hay que comprar
| # | Componente | Qué buscar | Precio aprox. |
|---|---|---|---|
| 1 | **ESP32-S3-DevKitC-1 N16R8** | "ESP32-S3 N16R8 DevKitC". Tiene que tener **PSRAM (R8)**. Mejor **sin pines soldados** | 6–8 € |
| 2 | **Batería LiPo 3,7 V** | **603450, 1000–1200 mAh**, con placa de protección y cables (máx. 50 × 34 × 6 mm) | 4–6 € |
| 3 | **Regulador 3,3 V de baja caída** | **HT7833** (500 mA, SOT-89 o TO-92) + 2 condensadores cerámicos de **10 µF** | 1 € |
| 4 | **Amplificador I2S MAX98357A** | Módulo morado típico (unos 19 × 18 mm) | 2 € |
| 5 | **Altavoz** | **28 mm, 8 Ω, 0,5–1 W** | 1 € |
| 6 | **Módulo microSD SPI** | Uno **pequeño, a 3,3 V, sin regulador** (unos 20 × 18 mm). Evita el grande azul con regulador AMS1117 | 1 € |
| 7 | **Interruptor deslizante** | **SS12D00** (de 3 patas) | 0,5 € |
| 8 | **Tornillos** | 4× **M2 × 12 mm autorroscantes** (carcasa) + 4× **M2 × 6 mm autorroscantes** (placa de botones) | 1–2 € |
| 9 | **Resistencias** | 2× **100 kΩ** (para medir la batería) | — |
| 10 | **Tarjeta microSD** | 8–32 GB, formateada en FAT32 | — |
| 11 | **Filamento** | Unos 90 g de PLA o PETG | — |
| | **Total aproximado** | | **≈ 17–22 €** |

---

## 2. Conexiones

### Alimentación
```
LiPo + ──► TP4056 B+          LiPo - ──► TP4056 B-
TP4056 OUT+ ──► interruptor ──► línea "VBAT" (3,0–4,2 V)
TP4056 OUT- ──► GND común

VBAT ──► HT7833 VIN     HT7833 VOUT ──► pin 3V3 del DevKit (+ VCC de pantalla y microSD)
         (10 µF de VIN a GND y 10 µF de VOUT a GND)
VBAT ──► VIN del MAX98357A   (el amplificador va directo a batería)
VBAT ──[100 kΩ]──┬──[100 kΩ]── GND
                 └──► GPIO 1  (nivel de batería)
```
⚠️ **No uses el pin 5V del DevKit** con la batería. Su regulador interno suele ser un AMS1117 y con una LiPo no llega a 3,3 V.
⚠️ **Reprograma siempre con el interruptor apagado** (USB del DevKit conectado y batería desconectada).

### Pantalla (GMT020-02)
| Pantalla | ESP32-S3 |
|---|---|
| GND | GND |
| VCC | 3V3 |
| SCL | GPIO 12 |
| SDA | GPIO 11 |
| RES | GPIO 10 |
| DC | GPIO 9 |
| BLK | GPIO 21 (brillo) |

### microSD (va en su propio bus SPI, porque la pantalla no tiene CS)
| microSD | ESP32-S3 |
|---|---|
| VCC / GND | 3V3 / GND |
| SCK | GPIO 39 |
| MOSI | GPIO 40 |
| MISO | GPIO 41 |
| CS | GPIO 42 |

### Sonido (MAX98357A)
| MAX98357A | ESP32-S3 |
|---|---|
| VIN / GND | VBAT / GND |
| BCLK | GPIO 5 |
| LRC | GPIO 6 |
| DIN | GPIO 7 |
| + / - | Altavoz |

### Botones (cada uno entre el GPIO y GND)
| Botón | GPIO | | Botón | GPIO |
|---|---|---|---|---|
| Arriba | 4 | | A | 18 |
| Abajo | 8 | | B | 47 |
| Izquierda | 16 | | Start | 13 |
| Derecha | 17 | | Select | 14 |
| Menú | 0 * | | Opción | 15 |

\* Si mantienes **Menú** pulsado al encender, el ESP32 entra en modo de programación. Es útil para recuperarlo si algo falla.

Pines que **no** se usan a propósito: 19 y 20 (USB), 26–37 (memoria flash y PSRAM octal), 38 y 48 (LED RGB del DevKit), 43 y 44 (UART), 3, 45 y 46 (pines de arranque).

---

## 3. Carcasa 3D

Archivos:
- `consola.scad`: modelo paramétrico de OpenSCAD. **Ajusta aquí las medidas.**
- `frontal.stl`, `trasera.stl`, `botones.stl`: listos para el laminador.
- `vista_*.png`: vistas de comprobación.

### ⚠️ Antes de imprimir, mide y ajusta en `consola.scad`
| Variable | Qué medir |
|---|---|
| `disp_w`, `disp_h`, `disp_t` | Largo, alto y grosor del módulo de pantalla (por defecto 58 × 35,5 × 4,5) |
| `aa_dx`, `aa_dy` | Si la zona visible no está centrada en el módulo, cuánto se desplaza |
| `disp_wire_side` | Lado por donde salen los pines de la pantalla (1 = derecha, -1 = izquierda, mirando la consola de frente) |
| `sw_h` | Altura del pulsador 6×6 desde la placa hasta la punta del botón |
| `batt` | Medidas de tu batería |
| `dk` | Medidas de tu DevKit (por defecto 69 × 26) |

Para regenerar cada pieza, cambia `PIEZA = "frontal"` (o `"trasera"` o `"botones"`), pulsa **F6** y luego **Exportar STL**. Con `PIEZA = "colision"` puedes comprobar si algún componente choca con la carcasa: si el resultado sale vacío, todo cabe.

### Impresión
| Pieza | Orientación | Soportes |
|---|---|---|
| Frontal | Cara delantera sobre la cama | No |
| Trasera | Cara trasera sobre la cama (el STL ya viene girado) | **Solo bajo los relieves de agarre** ("soportes solo desde la cama"). Si no quieres soportes, pon `grips = false` |
| Botones | Cara exterior sobre la cama | No |

Configuración recomendada: capa de 0,2 mm, 3 perímetros y 20 % de relleno. Los botones quedan mejor a 0,12–0,16 mm.

### Ergonomía
- Cruceta y A/B a la misma altura, en la zona natural de los pulgares. A/B inclinados como en las portátiles clásicas.
- Start/Select debajo, alcanzables sin soltar la consola. Menú y Opción arriba, lejos de pulsaciones accidentales.
- Esquina inferior derecha más redondeada, para que apoye mejor en la palma.
- Batería centrada y alta, para que el peso quede equilibrado.
- Dos relieves traseros donde apoyan los dedos.

### Distribución interna
- **Mitad frontal:** pantalla en su marco y placa perforada con los 10 pulsadores, atornillada a 4 columnas. Todas las posiciones de botón coinciden con la rejilla de 2,54 mm de la placa.
- **Mitad trasera:** batería (detrás de la pantalla), DevKit (detrás de los botones, con su USB accesible por el lateral para reprogramar), TP4056 (USB-C en el borde inferior y ventana para ver los LED de carga), amplificador, microSD, altavoz con rejilla e interruptor en el borde superior.

### Montaje de la placa de botones
1. Corta la placa perforada a **28 × 26 agujeros**.
2. Agujero (0,0) = esquina inferior izquierda **mirando la placa desde delante** (el lado de los botones). Coloca los pulsadores centrados en estos agujeros (columna, fila):
   - Cruceta: arriba (5,17), abajo (5,11), izquierda (2,14), derecha (8,14)
   - A (23,16), B (18,12), Select (10,3), Start (16,3), Menú (1,24), Opción (26,24)
3. Agranda a **2,2 mm** los agujeros (0,6), (27,6), (0,20) y (27,20). Ahí van los tornillos M2 × 6.

Los pulsadores 6×6 tienen las patas a 6,5 × 4,5 mm, que no coincide exactamente con la rejilla de 2,54. Normalmente entran doblando un poco las patas.
