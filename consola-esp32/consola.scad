// =====================================================================
//  Consola portátil ESP32-S3 + TFT 2" GMT020-02M-7P (ST7789)
//  Versión compacta con batería 18650 en portapilas (franja inferior)
//
//  Coordenadas internas: X, Y en el plano frontal; Z = profundidad
//  (0 = cara frontal). El módulo mx() del final deja el modelo
//  correcto visto de frente (cruceta a la izquierda).
//
//  PIEZA:
//    "frontal" | "trasera" | "tapa" | "botones" -> piezas para imprimir
//    "vista" | "montaje" | "explosion"       -> vistas de comprobación
//    "interior_trasera" | "interior_frontal"
//    "colision"  -> intersección carcasa/componentes (debe salir vacía)
// =====================================================================

PIEZA = "montaje";
$fn = 48;

// ---------------- CARCASA ----------------
W        = 84;     // ancho
H        = 125;    // alto
T        = 21;     // grosor del cuerpo
T_band   = 25;     // grosor en la franja de la batería (empuñadura)
band_len = 27;     // alto de la franja de la batería (desde abajo)
wall     = 2.5;
front_t  = 2.0;
back_t   = 2.0;
split_z  = 10;     // plano de unión
edge_r   = 2.5;
r_bl = 6; r_br = 6; r_tr = 6; r_tl = 6;
lip_h = 1.5; lip_t = 1.2; tol = 0.2;
texto = "";        // texto grabado bajo los botones (p. ej. un nombre)
texto_size = 6;

// ---------------- PANTALLA GMT020-02M-7P ----------------
disp_w = 62; disp_h = 37; disp_t = 5;
disp_cx = W/2; disp_cy = 101.5;      // módulo de y=83 a y=120
aa_w = 40.8; aa_h = 30.6;            // área visible (estándar 2" 240x320)
aa_dx = 0; aa_dy = 0;                // MIDE: desplazamiento del área visible
disp_pins_side = -1;                 // pines a la IZQUIERDA (vista frontal): así lo espera la PCB

// ---------------- BOTONES / PLACA PERFORADA ----------------
sw_h = 6.0;                          // altura total del pulsador 6x6
cap_out = 1.5; flange_t = 1.2; cap_clr = 0.25; stem_gap = 0.3;
pitch = 2.54;
pb_x0 = 8.98; pb_y0 = 25.5;          // esquina de la placa
pb_nx = 26; pb_ny = 21;              // 26 x 21 agujeros (66 x 53,3 mm)
pb_t = 1.6;
pb_z = front_t + flange_t + stem_gap + sw_h;
function g(n) = [pb_x0 + pitch/2 + n[0]*pitch, pb_y0 + pitch/2 + n[1]*pitch];

dpad_n = [4, 10];  a_n = [22, 12];  b_n = [17, 8];
sel_n = [9, 2];    start_n = [15, 2];
menu_n = [2, 19];  opt_n = [23, 19];
pb_mount_n = [[0,5],[25,5],[0,15],[25,15]];
extra_mounts = [[5.2, 110.2]];         // soporte extra de la PCB junto a la pantalla
// Contorno de la PCB (mismas coordenadas que generar_pcb.py)
pcb_outline = [[8.8,26],[75.2,26],[75.2,31.4],[81,31.4],[81,115.7],[74.7,115.7],[74.7,121.5],
               [27.5,121.5],[27.5,112.8],[3,112.8],[3,31.4],[8.8,31.4]];
pcb_back = pb_z + pb_t;              // cara trasera de la PCB
hdr_h = 2.5;                         // separador de plástico de los pines
dpad_arm_w = 8; dpad_len = 24; ab_d = 10;
pill_l = 11; pill_w = 4.5; pill_rot = 25; small_d = 5;

// ---------------- COMPONENTES ----------------
holder   = [75.5, 21, 20];   // portapilas 18650 (75x20x17 + celda que sobresale)
holder_c = [W/2, 3.2 + 21/2];
dk   = [69, 26, 4.8]; dk_p = [7.5, 86];               // DevKit pinchado en la PCB (placa + módulo/USB)
dk_usb = [22, 4.2];
tp   = [28, 17.5];   tp_p = [wall+0.2, 33];   // TP4056, USB-C hacia la pared izquierda (interna)
tp_led_x = 11;
amp  = [18, 19];     amp_p = [31, 62];              // MAX98357A pinchado en la PCB
sd   = [20, 18];     sd_p = [8, 54];
spk_d = 28; spk_t = 5; spk_c = [65.5, 62];
// interruptor KCD1-11 en el borde superior
sw_cut = [13.2, 8.2]; sw_body_d = 9; sw_bezel = [15, 10];
sw_x = 20; sw_z = 12.5;

boss_pos = [[5, 27.6], [W-5, 27.6], [5.5, H-5.5], [W-5.5, H-5.5]];
boss_d = 6;

// =====================================================================
module outline2d(inset=0) {
    hull() {
        translate([r_bl, r_bl])     circle(r=max(r_bl-inset, 0.01));
        translate([W-r_br, r_br])   circle(r=max(r_br-inset, 0.01));
        translate([W-r_tr, H-r_tr]) circle(r=max(r_tr-inset, 0.01));
        translate([r_tl, H-r_tl])   circle(r=max(r_tl-inset, 0.01));
    }
}
module band2d(inset=0) {   // franja inferior (misma silueta, recortada en Y)
    intersection() { outline2d(inset); translate([-1, -1]) square([W+2, band_len+1-inset]); }
}

module rbox(shape_h, r) {  // extrusión con aristas redondeadas
    minkowski() {
        translate([0,0,r]) linear_extrude(shape_h-2*r) children(0);
        sphere(r=r, $fn=20);
    }
}

module body() {
    rbox(T, edge_r) outline2d(edge_r);
    // empuñadura: franja más gruesa con rampa suave hacia el cuerpo
    hull() {
        rbox(T_band, 4) band2d(4);
        intersection() {
            rbox(T, edge_r) outline2d(edge_r);
            translate([-1, -1, -1]) cube([W+2, band_len + 18, T+2]);
        }
    }
}

module cavity() {
    translate([0,0,front_t]) linear_extrude(T-front_t-back_t) outline2d(wall);
    translate([0,0,front_t]) linear_extrude(T_band-front_t-back_t) band2d(wall);
}

module rrect(s, r) offset(r) square([s[0]-2*r, s[1]-2*r], center=true);
module pill(l, w) hull() { translate([-(l-w)/2,0]) circle(d=w); translate([(l-w)/2,0]) circle(d=w); }
module cross2d(len, w) { square([len, w], center=true); square([w, len], center=true); }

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
            translate([0,0,split_z-0.01]) linear_extrude(lip_h)
                difference() { outline2d(wall-lip_t); outline2d(wall); }
            for (p = boss_pos) translate([p[0], p[1], front_t-0.01]) cylinder(d=boss_d, h=split_z-front_t);
            for (n = pb_mount_n) translate([g(n)[0], g(n)[1], front_t-0.01]) cylinder(d=5, h=pb_z-front_t);
            for (q = extra_mounts) translate([q[0], q[1], front_t-0.01]) cylinder(d=4.4, h=pb_z-front_t);
            // marco de la pantalla
            translate([disp_cx, disp_cy, front_t-0.01]) linear_extrude(disp_t-1)
                difference() {
                    rrect([disp_w+2*tol+2.4, disp_h+2*tol+2.4], 1);
                    square([disp_w+2*tol, disp_h+2*tol], center=true);
                    translate([-disp_pins_side*disp_w/2, 0]) square([8, 24], center=true);
                }
        }
        // ventana de la pantalla con bisel
        translate([disp_cx+aa_dx, disp_cy+aa_dy, 0]) hull() {
            translate([0,0,front_t/2]) cube([aa_w+0.6, aa_h+0.6, front_t+2], center=true);
            translate([0,0,-0.5]) cube([aa_w+2.6, aa_h+2.6, 1], center=true);
        }
        translate([0,0,-1]) linear_extrude(front_t+2) btn_shapes(cap_clr);
        for (p = boss_pos) translate([p[0], p[1], 4]) cylinder(d=1.7, h=split_z);
        for (n = pb_mount_n) translate([g(n)[0], g(n)[1], front_t+1]) cylinder(d=1.7, h=pb_z);
        for (q = extra_mounts) translate([q[0], q[1], front_t+1]) cylinder(d=1.7, h=pb_z);
        // texto grabado (opcional), en la franja de la batería
        if (texto != "")
            translate([W/2, band_len/2 - 1, -0.01]) linear_extrude(0.6)
                mirror([1,0,0]) text(texto, size=texto_size, halign="center", valign="center",
                                      font="Liberation Sans:style=Bold");
    }
}

// =====================================================================
//  MITAD TRASERA
// =====================================================================
module wall_frame(p, s, h, zback=T-back_t, open_side="") {
    translate([p[0], p[1], zback-h+0.01]) linear_extrude(h)
        difference() {
            translate([-1.2-tol, -1.2-tol]) square([s[0]+2.4+2*tol, s[1]+2.4+2*tol]);
            translate([-tol, -tol]) square([s[0]+2*tol, s[1]+2*tol]);
            if (open_side == "left")  translate([-5, -tol]) square([6, s[1]+2*tol]);
            if (open_side == "right") translate([s[0]-1, -tol]) square([6, s[1]+2*tol]);
            translate([s[0]/2-3, -5]) square([6, s[1]+10]);   // paso de cables
        }
}

module back_shell() {
    difference() {
        union() {
            difference() {
                intersection() { body(); translate([-1,-1,split_z]) cube([W+2, H+2, T-split_z]); }
                cavity();
                translate([0,0,split_z-0.01]) linear_extrude(lip_h+tol)
                    difference() { outline2d(wall-lip_t-tol); outline2d(wall); }
            }
            for (p = boss_pos) translate([p[0], p[1], split_z]) cylinder(d=boss_d, h=T-back_t-split_z+0.01);
            wall_frame(tp_p, tp, 3, open_side="left");
            wall_frame(sd_p, sd, 2.5);
            translate([spk_c[0], spk_c[1], T-back_t-2.5+0.01]) difference() {
                cylinder(d=spk_d+2*tol+2.4, h=2.5);
                translate([0,0,-1]) cylinder(d=spk_d+2*tol, h=5);
            }
        }
        // tornillos
        for (p = boss_pos) {
            translate([p[0], p[1], split_z-1]) cylinder(d=2.4, h=T);
            translate([p[0], p[1], 14]) cylinder(d=4.6, h=T);
        }
        // rejilla del altavoz
        translate([spk_c[0], spk_c[1], T-back_t-1]) {
            cylinder(d=2, h=back_t+2, $fn=16);
            for (ring = [[4, 6], [8, 12], [11.5, 18]], i = [0 : ring[1]-1])
                rotate(i*360/ring[1]) translate([ring[0], 0, 0]) cylinder(d=2, h=back_t+2, $fn=16);
        }
        // USB-C del TP4056 (pared izquierda interna; montado boca abajo)
        translate([-1, tp_p[1] + tp[1]/2, T-back_t-1.6]) rotate([0,90,0])
            linear_extrude(wall+2) rrect([3.8, 9.6], 1.5);
        // ventana LED de carga
        translate([tp_p[0] + tp_led_x, tp_p[1] + tp[1]/2, T-back_t-1]) linear_extrude(back_t+2) rrect([2.2, 8], 1);
        // USB del DevKit (para reprogramar)
        translate([W-wall-1, dk_p[1]+dk[1]/2, pcb_back+hdr_h+1.6+1.6]) rotate([0,90,0])
            linear_extrude(wall+2) rrect([dk_usb[1], dk_usb[0]], 1.5);
    }
}

// =====================================================================
//  TAPA DE LA EMPUÑADURA (se pega sobre la trasera, encima de la batería)
// =====================================================================
module grip_cap() {
    difference() {
        intersection() { body(); translate([-1,-1,T]) cube([W+2, H+2, T_band]); }
        cavity();
        for (p = boss_pos) translate([p[0], p[1], 14]) cylinder(d=4.6, h=T);  // acceso a los tornillos
        // ventana de los LED de carga (atraviesa también la tapa)
        translate([tp_p[0] + tp_led_x, tp_p[1] + tp[1]/2, T-1]) linear_extrude(T_band) rrect([2.2, 8], 1);
    }
}

// El interruptor atraviesa la pared superior, que está repartida entre las
// dos mitades: se recorta en ambas.
module switch_cut() {
    translate([sw_x, H - wall - 1, sw_z]) rotate([-90,0,0])
        linear_extrude(wall + 2) square([sw_cut[0], sw_cut[1]], center=true);
}

// =====================================================================
//  BOTONES
// =====================================================================
cap_len = cap_out + front_t + flange_t + stem_gap - 0.2;

module cap_generic(flange_off=2) {
    linear_extrude(flange_t) offset(delta=flange_off) children(0);
    linear_extrude(cap_len) children(0);
    translate([0,0,-stem_gap+0.1]) linear_extrude(stem_gap) offset(delta=-1) children(0);
}
module dpad() {
    linear_extrude(flange_t) offset(delta=2) cross2d(dpad_len, dpad_arm_w);
    linear_extrude(cap_len) cross2d(dpad_len, dpad_arm_w);
    translate([0,0,-(pb_z - front_t - flange_t - 0.15)])
        cylinder(d=3, h=pb_z - front_t - flange_t - 0.15 + 0.01);
}
module buttons_plate() {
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
//  COMPONENTES (comprobación)
// =====================================================================
module components() {
    color("black") translate([disp_cx-disp_w/2, disp_cy-disp_h/2, front_t]) cube([disp_w, disp_h, disp_t]);
    color("green") translate([0, 0, pb_z]) linear_extrude(pb_t) polygon(pcb_outline);
    color("dimgray") for (n = [dpad_n+[3,0], dpad_n-[3,0], dpad_n+[0,3], dpad_n-[0,3],
                               a_n, b_n, sel_n, start_n, menu_n, opt_n])
        translate([g(n)[0]-3, g(n)[1]-3, pb_z-sw_h+1.5]) cube([6, 6, sw_h-1.5]);
    // portapilas 18650 con la celda
    color("silver") translate([holder_c[0]-holder[0]/2, holder_c[1]-holder[1]/2, front_t+0.1]) cube(holder);
    color("royalblue") translate([dk_p[0], dk_p[1], pcb_back+hdr_h]) cube(dk);
    color("black") translate([7.5+5, 86, pcb_back]) cube([58, 26, hdr_h]);   // tiras de pines
    color("navy") translate([tp_p[0], tp_p[1], T-back_t-5.5]) cube([tp[0], tp[1], 5.5]);
    color("purple") translate([amp_p[0], amp_p[1], pcb_back+hdr_h]) cube([amp[0], amp[1], 3]);
    color("dimgray") translate([56, 29, pcb_back]) cube([12, 10, 5]);     // HT7833 + condensadores
    color("green") translate([sd_p[0], sd_p[1], T-back_t-3.5]) cube([sd[0], sd[1], 3.5]);
    color("gold") translate([spk_c[0], spk_c[1], T-back_t-spk_t]) cylinder(d=spk_d, h=spk_t);
    // interruptor: cuerpo dentro, marco fuera
    color("red") {
        translate([sw_x, H-wall-sw_body_d/2+0.01, sw_z]) cube([13, sw_body_d, 8], center=true);
        translate([sw_x, H+1, sw_z]) cube([sw_bezel[0], 2, sw_bezel[1]], center=true);
    }
}
module buttons_in_place() {
    color("crimson") {
        translate([g(dpad_n)[0], g(dpad_n)[1], front_t+flange_t]) mirror([0,0,1]) dpad();
        for (n = [a_n, b_n]) translate([g(n)[0], g(n)[1], front_t+flange_t]) mirror([0,0,1]) cap_generic() circle(d=ab_d);
        for (n = [sel_n, start_n]) translate([g(n)[0], g(n)[1], front_t+flange_t]) mirror([0,0,1]) cap_generic(1.8) rotate(pill_rot) pill(pill_l, pill_w);
        for (n = [menu_n, opt_n]) translate([g(n)[0], g(n)[1], front_t+flange_t]) mirror([0,0,1]) cap_generic(1.8) circle(d=small_d);
    }
}

module front_final() difference() { front_shell(); switch_cut(); }
module back_final()  difference() { back_shell();  switch_cut(); }

// =====================================================================
module mx() translate([W,0,0]) mirror([1,0,0]) children();

mx() {
    if (PIEZA == "frontal") front_final();
    else if (PIEZA == "trasera") translate([0, H, T_band]) rotate([180,0,0]) back_final();
    else if (PIEZA == "botones") buttons_plate();
    else if (PIEZA == "tapa") translate([0,0,-T]) grip_cap();
    else if (PIEZA == "colision") intersection() { union() { front_final(); back_final(); grip_cap(); } components(); }
    else if (PIEZA == "colision_botones") intersection() { buttons_in_place(); union() { front_final(); components(); } }
    else if (PIEZA == "vista") {
        color("gainsboro") front_final(); color("gainsboro") back_final(); color("gainsboro") grip_cap();
        color("black") translate([disp_cx-disp_w/2, disp_cy-disp_h/2, front_t]) cube([disp_w, disp_h, disp_t]);
        color("red") translate([sw_x, H+1, sw_z]) cube([sw_bezel[0], 2, sw_bezel[1]], center=true);
        buttons_in_place();
    }
    else if (PIEZA == "interior_trasera") { color("lightsteelblue") back_final(); color("lightsteelblue") grip_cap(); components(); }
    else if (PIEZA == "interior_frontal") {
        color("gainsboro") front_final(); buttons_in_place();
        color("black") translate([disp_cx-disp_w/2, disp_cy-disp_h/2, front_t]) cube([disp_w, disp_h, disp_t]);
        color("silver") translate([holder_c[0]-holder[0]/2, holder_c[1]-holder[1]/2, front_t+0.1]) cube(holder);
        color("green", 0.8) translate([0, 0, pb_z]) linear_extrude(pb_t) polygon(pcb_outline);
    }
    else if (PIEZA == "explosion") {
        color("whitesmoke") front_final(); components(); buttons_in_place();
        translate([0,0,30]) color("lightsteelblue") back_final();
        translate([0,0,45]) color("steelblue") grip_cap();
    }
    else {
        color("whitesmoke", 0.35) front_final(); color("lightsteelblue", 0.35) back_final();
        color("steelblue", 0.35) grip_cap();
        components(); buttons_in_place();
    }
}
