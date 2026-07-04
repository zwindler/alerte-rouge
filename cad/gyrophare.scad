// =========================================================================
// Gyrophare Alerte Rouge - Boîtier ESP32 + NeoPixel Ring 16 LEDs
// =========================================================================

// === PARAMÈTRES ===

// ESP32 dev board
esp_l  = 51.6;
esp_w  = 28.8;
esp_h  = 4.6;    // Épaisseur totale PCB + composants
pcb_h  = 1.6;
usb_w  = 9;
usb_h  = 4.5;

// Anneau NeoPixel 16 LEDs
ring_od = 48;
ring_id = 30.7;
ring_h  = 3;

// Bouton
btn_d = 6;

// Boîtier - Base
wall    = 2.5;
cl      = 0.3;    // Tolérance d'impression (jeu mécanique)
overlap = 0.5;
base_d  = 70;
base_h  = 26;
floor_h = 2.5;

// === DIMENSIONS CALCULÉES ===

base_r  = base_d / 2;
base_id = base_d - 2 * wall;  // Diamètre intérieur principal (65 mm)
ring_z  = base_h - 5;         // Assise de l'anneau abaissée sous l'emboîtement

// Paramètres de la rainure d'emboîtement (hauteur 3mm)
joint_h   = 3.0; 
joint_d   = base_d - wall;    // Diamètre de la marche (67.5 mm)

// Boîtier - Capot (Le cône continue le diamètre extérieur de la base)
cap_bot_r = base_r;           // 35 mm (Diamètre 70 mm)
cap_top_r = cap_bot_r - 10;   // 25 mm (Diamètre 50 mm)
cap_h     = 36;

// === MODULES ===

module base() {
    // Sous-module : corps + piliers (sans évidement anneau)
    module base_body() {
        union() {
            difference() {
                // Corps extérieur (cylindre plein)
                cylinder(d=base_d, h=base_h, $fn=64);

                // Cavité intérieure principale (évidée depuis le haut)
                cav_h = base_h - floor_h + overlap;
                translate([0, 0, floor_h])
                    cylinder(d=base_id, h=cav_h, $fn=64);

                // Poche ESP dans le fond
                pocket_w = esp_w + 0.5;
                pocket_l = esp_l + 2;
                translate([0, 0, floor_h - 0.75])
                    cube([pocket_l, pocket_w, 1.5], center=true);

                // Chenal USB entre poche ESP et passage USB-C (mur X+)
                usb_channel_w = usb_w + 2;
                translate([25, 0, floor_h - 0.75])
                    cube([22, usb_channel_w, 1.5], center=true);

                // Rainure intérieure pour le capot (Feuillure supérieure)
                translate([0, 0, base_h - joint_h])
                    cylinder(d=joint_d - cl, h=joint_h + overlap, $fn=64);

                // Passage USB-C (mur X+)
                usb_cut_w = wall + 2*overlap;
                translate([base_r - usb_cut_w/2, 0, floor_h])
                    cube([usb_cut_w, usb_w + 2, usb_h + 2], center=true);

                // Trou bouton (mur Y+)
                btn_cut_w = wall + 2*overlap;
                translate([0, base_r - btn_cut_w/2, base_h/2])
                    cube([btn_d + 1, btn_cut_w, btn_d + 1], center=true);
            }

            // Supports anneau (4 piliers cylindriques)
            pillar_r = 3;
            pillar_cr = ring_od/2 - 2 + 3;
            pillar_h = base_h - 2 - floor_h;
            for (a = [45:90:315]) {
                rotate([0, 0, a])
                    translate([pillar_cr, 0, floor_h])
                        cylinder(r=pillar_r, h=pillar_h, $fn=16);
            }
        }
    }

    // Corps + piliers, puis évidement anneau en dernier
    difference() {
        base_body();
        translate([0, 0, ring_z])
            cylinder(d=ring_od + cl, h=ring_h + overlap, $fn=64);
    }
}

module cap() {
    roof_h = wall; // Épaisseur du sommet du capot

    difference() {
        union() {
            // Cône extérieur (démarre au niveau supérieur de la base)
            translate([0, 0, joint_h])
                cylinder(h=cap_h - joint_h, r1=cap_bot_r, r2=cap_top_r, $fn=64);
            
            // CORRECTION : Lèvre mâle d'emboîtement (calquée sur joint_d moins le jeu mécanique)
            cylinder(h=joint_h, d=joint_d - 2*cl, $fn=64);
        }
        
        // Évidement intérieur constant (Cône négatif déplacé de 'wall')
        translate([0, 0, -overlap])
            cylinder(h=cap_h - roof_h + overlap, r1=cap_bot_r - wall, r2=cap_top_r - wall, $fn=64);
    }
}

// === SÉLECTEUR DE RENDU ===
// Valeurs : "base" | "cap" | "assembly"
render_mode = "assembly";

if (render_mode == "base") {
    color("DimGray") base();
} else if (render_mode == "cap") {
    color("Crimson", 0.6) cap();
} else if (render_mode == "assembly") {
    // Base opaque
    color("DimGray") base();
    
    // Visualisation du NeoPixel Ring
    %translate([0, 0, ring_z]) color("LimeGreen", 0.8)
        difference() {
            cylinder(d=ring_od, h=ring_h, $fn=64);
            translate([0, 0, -overlap])
                cylinder(d=ring_id, h=ring_h + 2*overlap, $fn=64);
        }
        
    // Capot translucide mis en place (il descend de 'joint_h' dans la base)
    translate([0, 0, base_h - joint_h]) color("Tomato", 0.5) cap();
}