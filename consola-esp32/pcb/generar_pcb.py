#!/usr/bin/env python3
"""
Genera la placa base de la consola (KiCad 7) a partir de las mismas
coordenadas que la carcasa (consola.scad).

Coordenadas "modelo": x de izquierda a derecha MIRANDO LA CONSOLA DE FRENTE,
y de abajo arriba, en mm. En KiCad: X = x, Y = H - y (eje Y hacia abajo).
La cara F (delantera) de la PCB mira hacia la pantalla/botones.

Uso:  python3 generar_pcb.py  -> crea consola.kicad_pcb (sin rutear)
"""
import pcbnew, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "consola.kicad_pcb")
FP = "/usr/share/kicad/footprints"
H = 125.0

def mm(v): return pcbnew.FromMM(v)
def P(x, y): return pcbnew.VECTOR2I(mm(x), mm(H - y))

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)

# ---------------- reglas ----------------
ds = board.GetDesignSettings()
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetClearance(mm(0.2)); nc.SetTrackWidth(mm(0.3))
nc.SetViaDiameter(mm(0.7)); nc.SetViaDrill(mm(0.35))
ds.m_CopperEdgeClearance = mm(0.4)
ds.m_TrackMinWidth = mm(0.2)

# ---------------- redes ----------------
nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]

# ---------------- contorno ----------------
X0, X1, Y0, Y1 = 3.0, 81.0, 26.0, 121.5
outline = [
    (8.8, Y0), (75.2, Y0), (75.2, 31.4), (X1, 31.4),          # muesca torreta inf-dcha
    (X1, 115.7), (74.7, 115.7), (74.7, Y1),                     # muesca torreta sup-dcha
    (27.5, Y1), (27.5, 112.8), (X0, 112.8),                     # hueco interruptor + torreta sup-izda
    (X0, 31.4), (8.8, 31.4),                                    # muesca torreta inf-izda
]
for i in range(len(outline)):
    a, b = outline[i], outline[(i+1) % len(outline)]
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)

# ---------------- utilidades ----------------
def text(s, x, y, layer=pcbnew.F_SilkS, size=1.0, angle=0):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size*0.15))
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    if angle: t.SetTextAngleDegrees(angle)
    board.Add(t)

def load(lib, name, ref, x, y, rot=0, pads={}, side_back=False):
    f = pcbnew.FootprintLoad(os.path.join(FP, lib + ".pretty"), name)
    f.SetReference(ref); f.SetValue(name)
    f.SetPosition(P(x, y))
    if rot: f.SetOrientationDegrees(rot)
    for p in f.Pads():
        if p.GetNumber() in pads: p.SetNet(net(pads[p.GetNumber()]))
    board.Add(f)
    if side_back: f.Flip(f.GetPosition(), False)
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
    return f

def header(ref, pins, x, y, dx, dy, labels=None, side_back=False, lab_off=(0, 2.2), lab_angle=0):
    """Fila de pads THT 2,54 mm. pins = lista de nombres de red (o None)."""
    f = pcbnew.FOOTPRINT(board); f.SetReference(ref); f.SetPosition(P(x, y))
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
    for i, nn in enumerate(pins):
        p = pcbnew.PAD(f); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetLayerSet(p.PTHMask())
        p.SetShape(pcbnew.PAD_SHAPE_RECT if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(mm(1.7), mm(1.7))); p.SetDrillSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
        p.SetNumber(str(i+1))
        f.Add(p)
        p.SetPos0(pcbnew.VECTOR2I(mm(i*dx), mm(-i*dy)))
        p.SetPosition(P(x + i*dx, y + i*dy))
        if nn: p.SetNet(net(nn))
    board.Add(f)
    if labels:
        layer = pcbnew.B_SilkS if side_back else pcbnew.F_SilkS
        for i, l in enumerate(labels):
            text(l, x + i*dx + lab_off[0], y + i*dy + lab_off[1], layer, 0.8, lab_angle)
    return f

# =====================================================================
#  ESP32-S3-DevKitC-1 (por detrás, módulo hacia la tapa trasera)
#  J1 arriba (y alta), J3 abajo. Pin 1 en el extremo de la antena (izquierda),
#  pin 22 junto a los USB (derecha). MIDE LA SEPARACIÓN ENTRE FILAS.
# =====================================================================
DK_ROW_SPACING = 22.86       # distancia entre filas de pines (centro a centro)
DK_PIN22_X     = 74.5        # x del pin 22 (lado USB)
DK_CY          = 99.0        # centro entre filas
J1 = ["+3V3", "+3V3", None, "BTN_UP", "I2S_BCLK", "I2S_LRC", "I2S_DIN", "BTN_OPT",
      "BTN_LEFT", "BTN_RIGHT", "BTN_A", "BTN_DOWN", None, None, "LCD_DC", "LCD_CS",
      "SPI_MOSI", "SPI_SCK", "SPI_MISO", "LCD_RST", "+5V", "GND"]
J3 = ["GND", None, None, "VBAT_ADC", None, "SD_CS", None, "BTN_SELECT", "BTN_START",
      None, None, None, None, "BTN_MENU", None, None, "BTN_B", None, None, None, "GND", "GND"]
J1_LBL = ["3V3","3V3","RST","4","5","6","7","15","16","17","18","8","3","46","9","10","11","12","13","14","5V","G"]
J3_LBL = ["G","TX","RX","1","2","42","41","40","39","38","37","36","35","0","45","48","47","21","20","19","G","G"]
x_p1 = DK_PIN22_X - 21*2.54
header("U1_J1", J1, x_p1, DK_CY + DK_ROW_SPACING/2, 2.54, 0, J1_LBL, True, (0, -2.0), 90)
header("U1_J3", J3, x_p1, DK_CY - DK_ROW_SPACING/2, 2.54, 0, J3_LBL, True, (0, 2.0), 90)
text("ESP32-S3-DevKitC-1 (por detras, modulo hacia fuera)", 42, DK_CY, pcbnew.B_SilkS, 1.2)
text("USB (este lado)", 66, DK_CY - 4, pcbnew.B_SilkS, 1.2)

# =====================================================================
#  Pantalla GMT020-02M-7P: se conecta con 7 cables cortos a esta fila de pads
#  (borde izquierdo, fuera del DevKit para poder soldar por detrás)
# =====================================================================
LCD = ["GND", "+3V3", "SPI_SCK", "SPI_MOSI", "LCD_RST", "LCD_DC", "LCD_CS"]
LCD_LBL = ["GND", "VCC", "SCL", "SDA", "RES", "DC", "CS"]
LCD_X, LCD_Y0 = 5.2, 104.0
header("J1", LCD, LCD_X, LCD_Y0, 0, -2.54, LCD_LBL, True, (2.9, 0))
text("PANTALLA", LCD_X + 3, LCD_Y0 + 2.6, pcbnew.B_SilkS, 0.9)

# =====================================================================
#  Botones 6x6 (cara delantera). Centros iguales que en la carcasa.
# =====================================================================
def g(nx, ny): return (8.98 + 1.27 + 2.54*nx, 25.5 + 1.27 + 2.54*ny)
BTNS = {
    "SW_UP": ((4, 13), "BTN_UP"), "SW_DOWN": ((4, 7), "BTN_DOWN"),
    "SW_LEFT": ((1, 10), "BTN_LEFT"), "SW_RIGHT": ((7, 10), "BTN_RIGHT"),
    "SW_A": ((22, 12), "BTN_A"), "SW_B": ((17, 8), "BTN_B"),
    "SW_SELECT": ((9, 2), "BTN_SELECT"), "SW_START": ((15, 2), "BTN_START"),
    "SW_MENU": ((2, 19), "BTN_MENU"), "SW_OPT": ((23, 19), "BTN_OPT"),
}
for ref, (n, sig) in BTNS.items():
    cx, cy = g(*n)
    # SW_PUSH_6mm: origen en el pad 1; pads 1 en y=0, pads 2 en y=+4.5 (hacia abajo en KiCad)
    load("Button_Switch_THT", "SW_PUSH_6mm", ref, cx - 3.25, cy + 2.25, 0, {"1": sig, "2": "GND"})
    text(ref[3:], cx, cy - 4.6, pcbnew.F_SilkS, 0.9)

# =====================================================================
#  Amplificador MAX98357A (por detrás, cuelga hacia abajo)
# =====================================================================
AMP = ["I2S_LRC", "I2S_BCLK", "I2S_DIN", None, None, "GND", "VBAT"]
AMP_LBL = ["LRC", "BCLK", "DIN", "GAIN", "SD", "GND", "VIN"]
header("J2", AMP, 33.0, 80.5, 2.54, 0, AMP_LBL, True, (0, -2.2), 90)
text("MAX98357A", 40.6, 74.6, pcbnew.B_SilkS, 1.0)

# =====================================================================
#  microSD (módulo suelto, con cables) y alimentación
# =====================================================================
SDP = ["SD_CS", "SPI_SCK", "SPI_MOSI", "SPI_MISO", "+3V3", "GND"]
SD_LBL = ["CS", "SCK", "MOSI", "MISO", "3V3", "GND"]
header("J3", SDP, 5.6, 57.2, 0, -2.54, SD_LBL, True, (2.8, 0))
text("SD", 5.6, 60.3, pcbnew.F_SilkS, 1.0)

header("J4", ["VBAT", "GND"], 12.5, 30.0, 2.54, 0, ["BAT+", "GND"], False, (0, 2.0))
text("desde interruptor/TP4056", 20.0, 27.6, pcbnew.B_SilkS, 0.8)

# =====================================================================
#  Regulador opcional HT7833 (TO-92) + condensadores, o puente JP1
# =====================================================================
load("Package_TO_SOT_THT", "TO-92_Inline", "U2", 58.7, 31.5, 0, {"1": "GND", "2": "VBAT", "3": "+3V3"}, True)
text("U2 HT7833 opcional", 63.5, 39.0, pcbnew.B_SilkS, 0.8)
load("Capacitor_THT", "C_Disc_D3.0mm_W1.6mm_P2.50mm", "C1", 56.5, 36.5, 0, {"1": "VBAT", "2": "GND"}, True)
load("Capacitor_THT", "C_Disc_D3.0mm_W1.6mm_P2.50mm", "C2", 62.5, 36.5, 0, {"1": "+3V3", "2": "GND"}, True)
header("JP1", ["VBAT", "+5V"], 56.0, 41.0, 2.54, 0, None)
text("JP1: puentear si no hay U2", 63.0, 44.2, pcbnew.B_SilkS, 0.8)

# divisor de batería 100k/100k
load("Resistor_THT", "R_Axial_DIN0204_L3.6mm_D1.6mm_P7.62mm_Horizontal", "R1", 65.5, 29.5, 0,
     {"1": "VBAT", "2": "VBAT_ADC"}, True)
load("Resistor_THT", "R_Axial_DIN0204_L3.6mm_D1.6mm_P7.62mm_Horizontal", "R2", 64.0, 34.0, 0,
     {"1": "VBAT_ADC", "2": "GND"}, True)
text("R1 R2 100k", 69.3, 37.2, pcbnew.B_SilkS, 0.8)

# =====================================================================
#  Taladros de montaje M2 (coinciden con las columnas de la carcasa)
# =====================================================================
for i, (x, y) in enumerate([g(0, 5), g(25, 5), g(0, 15), g(25, 15), (5.2, 110.2)]):
    load("MountingHole", "MountingHole_2.2mm_M2", "H%d" % (i+1), x, y)

# títulos
text("Consola ESP32-S3 v1", 42, 66.5, pcbnew.F_SilkS, 1.0)

pcbnew.SaveBoard(OUT, board)
print("OK", OUT, "redes:", len(nets))
