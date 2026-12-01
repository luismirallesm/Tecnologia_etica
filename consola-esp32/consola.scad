// =====================================================================
//  Consola portátil ESP32-S3 + pantalla TFT 2" (ST7789, GMT020-02)
//  Carcasa paramétrica en dos mitades + botones impresos
//
//  Sistema de coordenadas (vista frontal):
//    X -> derecha, Y -> arriba, Z -> profundidad (0 = cara frontal,
//    T = cara trasera). Todas las medidas en mm.
//
//  Qué exportar (cambia PIEZA y pulsa F6 + exportar STL):
//    "frontal"  -> mitad delantera  (imprimir con la cara frontal abajo)
//    "trasera"  -> mitad trasera    (imprimir con la cara trasera abajo)
//    "botones"  -> cruceta + A/B + Start/Select + Menú/Opción
//    "montaje"  -> vista de comprobación con los componentes (no imprimir)
//    "colision" -> intersección carcasa/componentes (debe salir vacío)
// =====================================================================

PIEZA = "montaje";

$fn = 48;

// ---------------- MEDIDAS GENERALES ----------------
W        = 86;     // ancho
H        = 140;    // alto
T        = 26;     // grosor total
wall     = 2.5;    // grosor paredes laterales
front_t  = 2.0;    // grosor cara frontal
back_t   = 2.0;    // grosor cara trasera
split_z  = 12;     // plano de unión entre mitades
edge_r   = 2.5;    // redondeo de aristas
r_bl = 6; r_br = 14; r_tr = 6; r_tl = 6;  // radios de esquina (abajo-dcha grande, para la palma)
lip_h    = 1.5;    // pestaña de encaje
lip_t    = 1.2;
tol      = 0.2;    // holgura general de impresión

// ---------------- PANTALLA (GMT020-02) ----------------
// MIDE TU MÓDULO Y AJUSTA ESTOS VALORES
disp_w  = 58.0;   // largo del módulo (horizontal)
disp_h  = 35.5;   // alto del módulo
disp_t  = 4.5;    // grosor (cristal + PCB, sin pines)
disp_cx = W/2;
disp_cy = 108;
aa_w    = 40.8;   // área visible (horizontal)
aa_h    = 30.6;
aa_dx   = 0;      // desplazamiento del área visible respecto al centro del módulo
aa_dy   = 0;
disp_wire_side = 1;  // 1 = pines a la derecha, -1 = izquierda (mirando la consola de frente)

// ---------------- BOTONES Y PLACA PERFORADA ----------------
sw_h      = 5.0;   // altura del pulsador 6x6 (cuerpo + vástago) MÍDELO
cap_out   = 1.5;   // cuánto sobresale el botón de la carcasa
flange_t  = 1.2;   // pestaña que impide que el botón se salga
cap_clr   = 0.25;  // holgura botón-agujero (por lado)
stem_gap  = 0.3;
pitch     = 2.54;
pb_x0 = 8;  pb_y0 = 14;          // esquina de la placa perforada
pb_nx = 28; pb_ny = 26;          // agujeros de la placa (71 x 66 mm)
pb_t  = 1.6;
pb_z  = front_t + flange_t + stem_gap + sw_h;  // cara delantera de la placa

function g(n) = [pb_x0 + pitch/2 + n[0]*pitch, pb_y0 + pitch/2 + n[1]*pitch];

dpad_n  = [5, 14];
a_n     = [23, 16];
b_n     = [18, 12];
sel_n   = [10, 3];
start_n = [16, 3];
menu_n  = [1, 24];
opt_n   = [26, 24];
pb_mount_n = [[0,6],[27,6],[0,20],[27,20]];   // taladrar estos agujeros a 2,2 mm

dpad_arm_w = 8;  dpad_len = 24;
ab_d   = 10;
pill_l = 11; pill_w = 4.5; pill_rot = 25;
small_d = 5;

// ---------------- COMPONENTES INTERNOS (mitad trasera) ----------------
batt   = [50, 34, 6];     // LiPo 603450 (1200 mAh)
batt_c = [43, 110];
dk     = [69, 26, 9];     // ESP32-S3-DevKitC-1 sin pines soldados
dk_p   = [12.5, 40];      // esquina inf-izq; los USB quedan a la derecha
dk_usb = [22, 4.2];       // hueco USB pared derecha (ancho en Y, alto en Z)
tp     = [17.5, 28];      // TP4056 USB-C (ancho, largo)
tp_p   = [10, wall];      // USB hacia abajo
tp_led_y = 11;            // distancia de los LED al borde del USB
amp    = [19, 18];        // MAX98357A
amp_p  = [30, 8];
spk_d  = 28; spk_t = 5;   // altavoz 28 mm
spk_c  = [66, 22];
sd     = [20, 18];        // módulo microSD SPI (3,3 V)
sd_p   = [30, 69];
swt_x  = 18;              // interruptor deslizante (borde superior)

boss_pos = [[6,6],[78,8],[6,134],[80,134]];
grips  = true;            // relieves de agarre en la parte trasera
grip_h = 3;               // cuánto sobresalen
boss_d = 6;

// =====================================================================
//  GEOMETRÍA BÁSICA
// =====================================================================
module outline2d(inset=0) {
    hull() {
        translate([r_bl, r_bl])         circle(r=max(r_bl-inset, 0.01));
        translate([W-r_br, r_br])       circle(r=max(r_br-inset, 0.01));
        translate([W-r_tr, H-r_tr])     circle(r=max(r_tr-inset, 0.01));
        translate([r_tl, H-r_tl])       circle(r=max(r_tl-inset, 0.01));
    }
}

module body() {
    minkowski() {
        translate([0,0,edge_r]) linear_extrude(T-2*edge_r) outline2d(edge_r);
        sphere(r=edge_r, $fn=20);
    }
}

module cavity() {
    translate([0,0,front_t]) linear_extrude(T-front_t-back_t) outline2d(wall);
}

module rrect(s, r) {   // rectángulo redondeado centrado
    offset(r) square([s[0]-2*r, s[1]-2*r], center=true);
}

module pill(l, w) { hull() { translate([-(l-w)/2,0]) circle(d=w); translate([(l-w)/2,0]) circle(d=w); } }

module cross2d(len, w) { square([len, w], center=true); square([w, len], center=true); }

// Formas 2D de los botones (sin holgura)
module btn_shapes(extra=0) {
    translate(g(dpad_n))  offset(delta=extra) cross2d(dpad_len, dpad_arm_w);
    translate(g(a_n))     circle(d=ab_d + 2*extra);
    translate(g(b_n))     circle(d=ab_d + 2*extra);
    translate(g(sel_n))   rotate(pill_rot) pill(pill_l+2*extra, pill_w+2*extra);
    translate(g(start_n)) rotate(pill_rot) pill(pill_l+2*extra, pill_w+2*extra);
    translate(g(menu_n))  circle(d=small_d + 2*extra);
    translate(g(opt_n))   circle(d=small_d + 2*extra);
}

// =====================================================================
//  MITAD FRONTAL
// =====================================================================
module front_shell() {
    difference() {
        union() {
            difference() {
                intersection() { body(); translate([-1,-1,-1]) cube([W+2, H+2, split_z+1]); }
                cavity();
            }
            // pestaña de encaje
            translate([0,0,split_z-0.01]) linear_extrude(lip_h)
                difference() { outline2d(wall-lip_t); outline2d(wall); }
            // torretas de tornillo
            for (p = boss_pos) translate([p[0], p[1], front_t-0.01]) cylinder(d=boss_d, h=split_z-front_t);
            // soportes de la placa perforada
            for (n = pb_mount_n) translate([g(n)[0], g(n)[1], front_t-0.01]) cylinder(d=5, h=pb_z-front_t);
            // marco de la pantalla
            translate([disp_cx, disp_cy, front_t-0.01]) linear_extrude(disp_t-0.5)
                difference() {
                    rrect([disp_w+2*tol+2.4, disp_h+2*tol+2.4], 1);
                    square([disp_w+2*tol, disp_h+2*tol], center=true);
                    translate([disp_wire_side*disp_w/2, 0]) square([6, 22], center=true); // salida cables
                }
        }
        // ventana de la pantalla con bisel
        translate([disp_cx+aa_dx, disp_cy+aa_dy, 0]) hull() {
            translate([0,0,front_t/2]) cube([aa_w+0.6, aa_h+0.6, front_t+2], center=true);
            translate([0,0,-0.5]) cube([aa_w+2.6, aa_h+2.6, 1], center=true);
        }
        // agujeros de los botones
        translate([0,0,-1]) linear_extrude(front_t+2) btn_shapes(cap_clr);
        // agujeros guía de tornillos
        for (p = boss_pos) translate([p[0], p[1], 4]) cylinder(d=1.7, h=split_z);
        for (n = pb_mount_n) translate([g(n)[0], g(n)[1], front_t+1]) cylinder(d=1.7, h=pb_z);
    }
}

// =====================================================================
//  MITAD TRASERA
// =====================================================================
module wall_frame(p, s, h, open_side="") {   // marco de posicionamiento sobre la cara trasera
    translate([p[0], p[1], T-back_t-h+0.01]) linear_extrude(h)
        difference() {
            translate([-1.2-tol, -1.2-tol]) square([s[0]+2.4+2*tol, s[1]+2.4+2*tol]);
            translate([-tol, -tol]) square([s[0]+2*tol, s[1]+2*tol]);
            if (open_side == "bottom") translate([-tol, -5]) square([s[0]+2*tol, 5]);
            if (open_side == "right")  translate([s[0]-1, -tol]) square([5, s[1]+2*tol]);
            // ranuras para cables
            translate([s[0]/2-3, -5]) square([6, s[1]+10]);
        }
}

module back_shell() {
    difference() {
        union() {
            difference() {
                intersection() { body(); translate([-1,-1,split_z]) cube([W+2, H+2, T]); }
                cavity();
                // rebaje para la pestaña
                translate([0,0,split_z-0.01]) linear_extrude(lip_h+tol)
                    difference() { outline2d(wall-lip_t-tol); outline2d(wall); }
            }
            // torretas
            for (p = boss_pos) translate([p[0], p[1], split_z]) cylinder(d=boss_d, h=T-back_t-split_z+0.01);
            // batería
            wall_frame([batt_c[0]-batt[0]/2, batt_c[1]-batt[1]/2], [batt[0], batt[1]], 4);
            // ESP32-S3 DevKit
            wall_frame(dk_p, [dk[0], dk[1]], 3, "right");
            // TP4056 (montado boca abajo: el USB-C apoya en la tapa)
            wall_frame(tp_p, [tp[0], tp[1]], 3, "bottom");
            // amplificador
            wall_frame(amp_p, amp, 2.5);
            // microSD
            wall_frame(sd_p, sd, 2.5);
            // aro del altavoz
            translate([spk_c[0], spk_c[1], T-back_t-2.5+0.01]) difference() {
                cylinder(d=spk_d+2*tol+2.4, h=2.5);
                translate([0,0,-1]) cylinder(d=spk_d+2*tol, h=5);
            }
            // relieves de agarre (solo por fuera)
            if (grips) intersection() {
                for (gx = [13, W-13]) hull() for (gy = [45, 75])
                    translate([gx, gy, T-1.5]) scale([1, 1, (grip_h+1.5)/7]) sphere(d=14, $fn=32);
                translate([-1, -1, T-back_t]) cube([W+2, H+2, 10]);
            }
            // soporte del interruptor
            translate([swt_x-7, H-wall-8.5, 16]) cube([14, 8.6, T-back_t-16+0.01]);
        }
        // tornillos: paso + alojamiento de la cabeza
        for (p = boss_pos) {
            translate([p[0], p[1], split_z-1]) cylinder(d=2.4, h=T);
            translate([p[0], p[1], 16]) cylinder(d=4.6, h=T);
        }
        // rejilla del altavoz
        translate([spk_c[0], spk_c[1], T-back_t-1]) {
            cylinder(d=2, h=back_t+2, $fn=16);
            for (ring = [[4, 6], [8, 12], [11.5, 18]], i = [0 : ring[1]-1])
                rotate(i*360/ring[1]) translate([ring[0], 0, 0]) cylinder(d=2, h=back_t+2, $fn=16);
        }
        // USB-C del cargador (borde inferior)
        translate([tp_p[0]+tp[0]/2, -1, T-back_t-1.6]) rotate([-90,0,0])
            linear_extrude(wall+2) rrect([9.6, 3.8], 1.5);
        // ventana de los LED de carga
        translate([tp_p[0]+tp[0]/2, tp_p[1]+tp_led_y, T-back_t-1]) linear_extrude(back_t+2) rrect([8, 2.2], 1);
        // USB del DevKit (pared derecha, solo para reprogramar)
        translate([W-wall-1, dk_p[1]+dk[1]/2, T-back_t-1.6-dk_usb[1]/2+0.3]) rotate([0,90,0])
            linear_extrude(wall+2) rrect([dk_usb[1], dk_usb[0]], 1.5);
        // interruptor: alojamiento del cuerpo, patas y ranura del mando
        translate([swt_x-4.5, H-wall-4.1, 15.9]) cube([9, 4.2, 3.8]);
        translate([swt_x-3.6, H-wall-9,   15.9]) cube([7.2, 5, 2.6]);
        translate([swt_x-2.9, H-wall-1,   16.6]) cube([5.8, wall+2, 2.4]);
    }
}

// =====================================================================
//  BOTONES
// =====================================================================
cap_len = cap_out + front_t + flange_t + stem_gap - 0.2;

module cap_generic(flange_off=2) {
    // children(0): forma 2D del botón
    linear_extrude(flange_t) offset(delta=flange_off) children(0);
    linear_extrude(cap_len) children(0);
    // tetón que apoya sobre el pulsador
    translate([0,0,-stem_gap+0.1]) linear_extrude(stem_gap) offset(delta=-1) children(0);
}

module dpad() {
    // impreso con la cara exterior hacia arriba
    linear_extrude(flange_t) offset(delta=2) cross2d(dpad_len, dpad_arm_w);
    linear_extrude(cap_len) cross2d(dpad_len, dpad_arm_w);
    // pivote central (sale por detrás)
    translate([0,0,-(pb_z - front_t - flange_t - 0.15)])
        cylinder(d=3, h=pb_z - front_t - flange_t - 0.15 + 0.01);
}

module buttons_plate() {
    // todos con la cara exterior sobre la cama (mejor acabado, sin soportes)
    translate([0,0,cap_len]) mirror([0,0,1]) {
        translate([20, 20, 0]) dpad();
        translate([50, 20, 0]) cap_generic() circle(d=ab_d);
        translate([66, 20, 0]) cap_generic() circle(d=ab_d);
        translate([45, 40, 0]) cap_generic(1.8) pill(pill_l, pill_w);
        translate([65, 40, 0]) cap_generic(1.8) pill(pill_l, pill_w);
        translate([10, 45, 0]) cap_generic(1.8) circle(d=small_d);
        translate([22, 45, 0]) cap_generic(1.8) circle(d=small_d);
    }
}

// =====================================================================
//  MODELOS DE COMPONENTES (para comprobar que todo cabe)
// =====================================================================
module components() {
    // pantalla
    color("black") translate([disp_cx-disp_w/2, disp_cy-disp_h/2, front_t]) cube([disp_w, disp_h, disp_t]);
    // placa perforada + pulsadores
    color("tan") translate([pb_x0, pb_y0, pb_z]) cube([pb_nx*pitch, pb_ny*pitch, pb_t]);
    color("dimgray") for (n = [dpad_n+[3,0], dpad_n-[3,0], dpad_n+[0,3], dpad_n-[0,3],
                               a_n, b_n, sel_n, start_n, menu_n, opt_n])
        translate([g(n)[0]-3, g(n)[1]-3, pb_z-sw_h+1.5]) cube([6, 6, sw_h-1.5]);
    // batería
    color("silver") translate([batt_c[0]-batt[0]/2, batt_c[1]-batt[1]/2, T-back_t-batt[2]]) cube(batt);
    // DevKit
    color("royalblue") translate([dk_p[0], dk_p[1], T-back_t-dk[2]]) cube(dk);
    // TP4056
    color("navy") translate([tp_p[0], tp_p[1], T-back_t-5]) cube([tp[0], tp[1], 5]);
    // amplificador
    color("purple") translate([amp_p[0], amp_p[1], T-back_t-3]) cube([amp[0], amp[1], 3]);
    // microSD
    color("green") translate([sd_p[0], sd_p[1], T-back_t-3.5]) cube([sd[0], sd[1], 3.5]);
    // altavoz
    color("gold") translate([spk_c[0], spk_c[1], T-back_t-spk_t]) cylinder(d=spk_d, h=spk_t);
    // interruptor
    color("red") translate([swt_x-4.3, H-wall-3.9, 16]) cube([8.6, 3.9, 3.5]);
}

module buttons_in_place() {
    color("crimson") {
        translate([g(dpad_n)[0], g(dpad_n)[1], front_t+flange_t]) mirror([0,0,1]) dpad();
        for (n = [a_n, b_n]) translate([g(n)[0], g(n)[1], front_t+flange_t]) mirror([0,0,1]) cap_generic() circle(d=ab_d);
        for (n = [sel_n, start_n]) translate([g(n)[0], g(n)[1], front_t+flange_t]) mirror([0,0,1]) cap_generic(1.8) rotate(pill_rot) pill(pill_l, pill_w);
        for (n = [menu_n, opt_n]) translate([g(n)[0], g(n)[1], front_t+flange_t]) mirror([0,0,1]) cap_generic(1.8) circle(d=small_d);
    }
}

// =====================================================================
//  SALIDA
// =====================================================================
// El modelo se diseña "mirando desde dentro"; esta simetría lo deja
// correcto visto desde delante (cruceta a la izquierda, A/B a la derecha).
module mx() translate([W,0,0]) mirror([1,0,0]) children();

mx() { if (PIEZA == "frontal") {
    front_shell();
} else if (PIEZA == "trasera") {
    // girada para imprimir con la cara trasera sobre la cama
    translate([0, H, T]) rotate([180,0,0]) back_shell();
} else if (PIEZA == "botones") {
    buttons_plate();
} else if (PIEZA == "colision") {
    intersection() { union() { front_shell(); back_shell(); } components(); }
} else if (PIEZA == "vista") {
    color("gainsboro") front_shell();
    color("gainsboro") back_shell();
    color("black") translate([disp_cx-disp_w/2, disp_cy-disp_h/2, front_t]) cube([disp_w, disp_h, disp_t]);
    buttons_in_place();
} else if (PIEZA == "interior_trasera") {
    color("lightsteelblue") back_shell();
    components();
} else if (PIEZA == "interior_frontal") {
    color("gainsboro") front_shell();
    buttons_in_place();
    color("black") translate([disp_cx-disp_w/2, disp_cy-disp_h/2, front_t]) cube([disp_w, disp_h, disp_t]);
    color("tan", 0.8) translate([pb_x0, pb_y0, pb_z]) cube([pb_nx*pitch, pb_ny*pitch, pb_t]);
} else if (PIEZA == "explosion") {
    color("whitesmoke") front_shell();
    components();
    buttons_in_place();
    translate([0,0,25]) color("lightsteelblue", 0.9) back_shell();
} else {
    color("whitesmoke", 0.35) front_shell();
    color("lightsteelblue", 0.35) back_shell();
    components();
    buttons_in_place();
}
}
