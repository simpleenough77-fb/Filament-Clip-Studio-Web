// =====================================================================
// Filament Clip Studio - parametric clip template  (v2)
//
// Anatomy: face plate, groove, legs (inside / outside walls) with
// fasteners, tunnel, sleeve (roof that slides over a holder post), NFC.
//
// Coordinate frame (as printed, face DOWN on the bed):
//   X = across the spool, left plate edge at x = 0
//   Y = along the spool's circumference, plate centred on y = 0
//   Z = toward the spool's axis; z = 0 is the label face
// The spool axis runs along X at z = spool_axis_z (computed below), so
// everything that "follows the curve" is a circle around that line.
//
// Vendor presets live in clip_template.json (Customizer parameter sets):
//   GUI : Window > Customizer, pick a preset from the dropdown
//   CLI : openscad -p clip_template.json -P "Bambu Lab" -o out.stl clip_template.scad
//
// OpenSCAD crash course (the 90% you need):
//   cube([x,y,z])  cylinder(h, r|d)  sphere(r)        primitives
//   translate / rotate([ax,ay,az]) / mirror([1,0,0]) / scale([sx,sy,sz])
//   union() / difference() / intersection()   CSG; difference keeps the FIRST child
//   hull()                 convex wrap (rounded plates, pyramids)
//   linear_extrude(h) 2D   2D shape -> straight prism
//   rotate_extrude() 2D    2D profile spun around Z -> rings (tunnel flare)
//   polygon([[x,y],...])   any 2D outline
//   module m(){...}  function f(x) = ...;   for (i=[a:b]) / for (v=list)
//   Variables are constants; the LAST assignment wins. Use cond ? a : b.
//   "// [a:step:b]" or "// [a, b]" after a top-level variable = Customizer widget.
// Debug: # highlight   % ghost   ! render only this   * disable
// =====================================================================

/* [Spool] */
spool_w      = 68;     // [40:0.1:90]  outer width across both flanges
flange_t     = 3.5;    // [0.8:0.1:6]  thickness of each flange
spool_d      = 200;    // [150:1:250]  flange outer diameter (groove follows it)
groove_floor = 1.5;    // [0.6:0.1:3] plate thickness left under the flange at mid-length (= plate_t: no groove)
fit_clear    = 0.25;   // [0:0.05:1]   gap between a wall and the flange face

/* [Face plate] */
plate_t      = 3.0;    // [2:0.1:5]
corner_r     = 3.0;    // [0:0.5:6]
min_length   = 33;     // [20:0.5:60]  plate length never goes below this
with_text    = false;  // the studio normally adds text; this is for quick tests
line1 = "Bambu Lab";
line2 = "PLA Basic";
line3 = "Jade White";
font_name    = "Liberation Sans:style=Bold";
text_size    = 4.2;    // [2:0.1:8]
text_depth   = 0.6;    // [0.2:0.1:1.5]

/* [Legs] */
leg_t          = 2.0;  // [1:0.1:4]   every wall is this thick
leg_round      = 3.0;  // [0:0.5:6]   radius on the wall's top corners at the plate ends
inside_attach  = "latch";  // [none, latch, button, spike, channel]
outside_legs   = false;    // walls outside the spool (Creality, Protopasta, Hobby Lobby)
outside_attach = "none";   // [none, latch, spike]
// Plain contra walls (attach = none): how far they reach down the flange
contra_reach   = 6;    // [2:0.5:20]

/* [Latch - catches a ledge] */
ledge_depth  = 8.1;    // [1:0.1:25]  rim to the ledge's catch face, measured down the flange
latch_depth  = 0.8;    // [0.3:0.1:3] how far the hook reaches over the ledge
latch_ramp   = 7.0;    // [1:0.5:15]  lead-in ramp length (toward the spool axis)
latch_tip    = 0.4;    // [0:0.1:2]   straight land before the ramp

/* [Button - pops into flange holes] */
hole_depth   = 10.2;   // [2:0.1:30]  rim to hole centre, measured down the flange
button_count = 2;      // [1:1:2]
button_pitch = 40;     // [0:0.5:80]  centre-to-centre along the circumference (count 2)
button_len   = 5.0;    // [1.5:0.1:12] hole size ALONG the circumference (round: = width)
button_wid   = 5.0;    // [1.5:0.1:12] hole size ACROSS (radial)
button_clear = 0.2;    // [0:0.05:0.6] per side
button_h     = 2.5;    // [0.5:0.1:6] how far it sticks out (about flange thickness)
button_chamfer = 0.5;  // [0:0.1:1.5] lead-in on the tip

/* [Channel - wall grips a bead on the flange's inner face (Protopasta plastic)] */
bead_h        = 3.0;   // [1:0.1:8]   channel height, measured down from the rim
bead_t        = 2.0;   // [0.5:0.1:4] channel depth into the wall (wall becomes leg_t + this)
channel_reach = 15;    // [5:0.5:25]  wall height, measured down from the rim
relief_w      = 3.2;   // [0:0.1:8]   flex slot splitting the gripping lip at mid-length (0 = none)
relief_top    = 2.0;   // [0.5:0.5:6] solid material left above the flex slot

/* [Spike - bites into cardboard] */
spike_depth  = 6;      // [1:0.5:25]  rim to the spike row
spike_count  = 4;      // [1:1:12]
spike_h      = 1.2;    // [0.3:0.1:3] point height
spike_base   = 2.0;    // [0.8:0.1:5] square base size

/* [Tunnel] */
tunnel_od    = 5.0;    // [3:0.1:8]
tunnel_bore  = 2.2;    // [1.9:0.05:3.5]
tunnel_sink  = 0.5;    // [0:0.1:2]   how far the tube sinks into the plate
flare_r      = 0.6;    // [0:0.1:1.2] rounded entry/exit radius on the bore

/* [Sleeve - roof that slides over a holder post] */
with_sleeve  = true;
slot_h       = 7.5;    // [5:0.1:12]  plate back to roof underside (post ~6.8 + clearance)
roof_t       = 2.0;    // [1.2:0.1:4]

/* [NFC pocket] */
with_nfc     = false;
nfc_d        = 25;
nfc_clear    = 0.4;
nfc_depth    = 0.5;

/* [Quality] */
$fn = 64;
ring_fn = 720;         // facets for the big spool-sized circles
eps = 0.01;

// =========================== derived values ===========================

R            = spool_d / 2;
spool_axis_z = groove_floor + R;      // flange rim touches z = groove_floor at y = 0

// x positions on the LEFT side (right side is mirrored)
x_flange_out = outside_legs ? leg_t + fit_clear : 0;   // flange outer face
x_flange_in  = x_flange_out + flange_t;                // flange inner face
x_wall_in    = x_flange_in + fit_clear;                // inside wall, face toward flange
plate_w      = spool_w + 2 * x_flange_out;             // ~2 mm wider per side with outside legs

roof_top     = plate_t + slot_h + roof_t;

// Plate length: buttons need room for both buttons, latches/spikes use the minimum
button_span  = (button_count == 2 ? button_pitch : 0) + button_len;  // outer edge to outer edge
plate_h      = (inside_attach == "button") ? max(min_length, button_span) : min_length;

// How far (radially, from the rim) a wall must reach to carry its fastener
function reach(kind) =
    kind == "latch"  ? ledge_depth + latch_tip + latch_ramp + 0.5 :
    kind == "button" ? hole_depth + button_wid/2 + 1.5 :
    kind == "spike"  ? spike_depth + spike_base/2 + 1 :
    kind == "channel" ? channel_reach :
                       contra_reach;

inside_reach  = max(reach(inside_attach),
                    with_sleeve ? roof_top - groove_floor : 0);
outside_reach = reach(outside_attach);

// ============================ helpers =================================

module rounded_rect(w, h, t, r) {          // x 0..w, y -h/2..h/2
    hull() for (sx=[r, w-r], sy=[-h/2+r, h/2-r])
        translate([sx, sy, 0]) cylinder(h=t, r=max(r, eps));
}

// A cylinder of radius r around the spool axis, spanning x0..x1
module spool_cyl(r, x0, x1) {
    translate([x0, 0, spool_axis_z]) rotate([0, 90, 0])
        cylinder(h=x1 - x0, r=r, $fn=ring_fn);
}

// Keep only the part of a ring that sits on the plate (near side, plate length)
module on_plate() {
    intersection() {
        children();
        translate([-50, -plate_h/2, -1]) cube([plate_w + 100, plate_h, spool_axis_z + 1]);
    }
}

// Place a child at radial depth d (from the rim) and arc position y,
// oriented so local Y is tangent to the flange curve and local Z points
// toward the plate (outward, radially).
module on_curve(d, y) {
    rr = R - d;
    a  = asin(y / rr);
    translate([0, 0, spool_axis_z]) rotate([a, 0, 0]) translate([0, 0, -rr])
        children();
}

// ============================ face plate ==============================

module label_text() {
    lines = [line1, line2, line3];
    pitch = text_size * 1.4;
    translate([plate_w/2, 0, 0]) mirror([1,0,0])
        for (i = [0:2]) translate([0, (1-i)*pitch, -eps])
            linear_extrude(text_depth + eps)
                text(lines[i], size=text_size, font=font_name,
                     halign="center", valign="center");
}

// Groove: everything inside the 200 mm circle, across the flange band, is
// removed, so the plate rides on both rims with groove_floor left at mid-length.
module groove_cut() {
    for (side = [0, 1])
        mirror_side(side)
            intersection() {
                spool_cyl(R, x_flange_out - (outside_legs ? 0 : 1), x_wall_in);
                translate([-1, -plate_h, -1]) cube([x_wall_in + 1, 2*plate_h, plate_t + 2]);
            }
}

module face_plate() {
    difference() {
        rounded_rect(plate_w, plate_h, plate_t, corner_r);
        groove_cut();
        if (with_text) label_text();
    }
}

// ============================ legs ====================================

// Right side = left side mirrored about the plate's centre line
module mirror_side(side) {
    if (side == 0) children();
    else translate([plate_w, 0, 0]) mirror([1, 0, 0]) children();
}

// A wall from x0 to x0+leg_t, standing from z0, whose top edge follows
// the flange curve: everything closer to the axis than (R - reach) is removed.
// The wall's side outline is drawn in 2D (Y across, Z up), its top corners
// rounded with offset(): shrink by leg_round, then grow back with round joins.
// The outline starts below z0 so only the TOP corners get rounded; the part
// below z0 is clipped off again.
module wall_profile(z0, reach_r) {
    ext = leg_round + 1;
    intersection() {
        offset(r = leg_round) offset(delta = -leg_round)
            difference() {
                translate([-plate_h/2, z0 - ext]) square([plate_h, spool_axis_z - z0 + ext]);
                translate([0, spool_axis_z]) circle(r = R - reach_r, $fn = ring_fn);
            }
        translate([-plate_h/2 - 1, z0]) square([plate_h + 2, spool_axis_z]);
    }
}

// Extrude that outline across the wall thickness.
// rotate([90,0,90]) maps 2D X -> Y, 2D Y -> Z, and extrudes along +X.
module wall(x0, z0, reach_r, t = leg_t) {
    translate([x0, 0, 0]) rotate([90, 0, 90])
        linear_extrude(t) wall_profile(z0, reach_r);
}

// Trim a fastener to its wall's rounded outline (so nothing pokes past the corners)
module trim_to_wall(z0, reach_r, x0) {
    intersection() {
        children();
        wall(x0 - 6, z0, reach_r, 12);
    }
}

// Channel wall: leg_t + bead_t thick. A channel following the rim's curve
// (from the rim down to bead_h) is cut into the face toward the flange, so the
// wall snaps over the bead; a relief slot at mid-length lets the lip flex.
module channel_wall() {
    x0 = x_wall_in;
    difference() {
        wall(x0, plate_t - eps, inside_reach, leg_t + bead_t);
        difference() {                                   // the channel
            spool_cyl(R,          x0 - 1, x0 + bead_t);
            spool_cyl(R - bead_h, x0 - 2, x0 + bead_t + 1);
        }
        if (relief_w > 0)                                // the flex slot
            translate([x0 - 1, -relief_w/2, plate_t])
                cube([bead_t + 1, relief_w, groove_floor + inside_reach - relief_top - plate_t]);
    }
}

// ---- fasteners, drawn in a LOCAL frame: wall face at x = 0, pointing -X ----

// Latch = a disc around the spool axis (its rim is the flat catch face)
// minus a cone (the lead-in ramp), then trimmed to the plate.
// The 0.5 mm extension into the wall avoids paper-thin faces.
module latch_local() {
    rc = R - ledge_depth;                   // radius of the catch face
    on_plate() difference() {
        spool_cyl(rc, -latch_depth, 0.5);
        translate([-latch_depth - eps, 0, spool_axis_z]) rotate([0, 90, 0])
            cylinder(h=latch_depth + 0.5 + 2*eps,
                     r1=rc - latch_tip,
                     r2=rc - latch_tip - latch_ramp * (latch_depth + 0.5)/latch_depth,
                     $fn=ring_fn);
        // nothing past the end of the ramp (keeps it below the wall top)
        spool_cyl(rc - latch_tip - latch_ramp, -latch_depth - 1, 1);
    }
}

module button_local(y) {
    L = button_len - 2*button_clear;
    W = button_wid - 2*button_clear;
    k = 1 - 2*button_chamfer / min(L, W);  // tip scale for the chamfer
    on_curve(hole_depth, y)
        scale([1, L, W])
            rotate([0, -90, 0])              // cylinder axis Z -> -X
                translate([0, 0, -eps])
                    cylinder(h=button_h + eps, d1=1, d2=max(k, 0.2));
}

module spike_local(y) {
    on_curve(spike_depth, y)
        hull() {
            translate([0, -spike_base/2, -spike_base/2]) cube([eps, spike_base, spike_base]);
            translate([-spike_h, 0, 0]) sphere(r=0.05, $fn=8);
        }
}

function spread(n, span) = n == 1 ? [0] : [for (i=[0:n-1]) -span/2 + i*span/(n-1)];

module fastener_local(kind) {
    if (kind == "latch") latch_local();
    if (kind == "button")
        for (y = button_count == 2 ? [-button_pitch/2, button_pitch/2] : [0])
            button_local(y);
    if (kind == "spike")
        for (y = spread(spike_count, plate_h - 2*spike_base - 4))
            spike_local(y);
}

// dir = -1: fastener points toward -X (inside wall -> flange)
// dir = +1: fastener points toward +X (outside wall -> flange)
module fastener(kind, x_face, dir) {
    translate([x_face, 0, 0]) mirror([dir > 0 ? 1 : 0, 0, 0])
        fastener_local(kind);
}

module legs_one_side() {
    // inside wall: stands on the plate, face toward the flange at x_wall_in
    if (inside_attach == "channel") channel_wall();
    else {
        wall(x_wall_in, plate_t - eps, inside_reach);
        trim_to_wall(plate_t - eps, inside_reach, x_wall_in)
            fastener(inside_attach, x_wall_in, -1);
    }

    // outside wall: forms the plate's outer edge, rises from the face,
    // trimmed to the plate's rounded corners
    if (outside_legs) {
        intersection() {
            union() {
                wall(0, 0, outside_reach);
                trim_to_wall(0, outside_reach, leg_t)
                    fastener(outside_attach, leg_t, +1);
            }
            linear_extrude(spool_axis_z) projection() rounded_rect(plate_w, plate_h, 1, corner_r);
        }
    }
}

module legs() {
    for (side = [0, 1]) mirror_side(side) legs_one_side();
}

// ============================ tunnel ==================================

tunnel_z = plate_t + tunnel_od/2 - tunnel_sink;

module tunnel_body() {
    translate([plate_w/2, plate_h/2, tunnel_z]) rotate([90, 0, 0])
        cylinder(h=plate_h, d=tunnel_od);
}

// Rounded entry: a quarter-round profile spun around the bore axis
module flare() {
    rotate_extrude()
        difference() {
            square([tunnel_bore/2 + flare_r, flare_r + eps]);
            translate([tunnel_bore/2 + flare_r, flare_r]) circle(r=flare_r);
        }
}

module tunnel_cut() {
    translate([plate_w/2, 0, tunnel_z]) {
        rotate([90, 0, 0]) cylinder(h=plate_h + 2, d=tunnel_bore, center=true);
        if (flare_r > 0) {
            translate([0, -plate_h/2 - eps, 0]) rotate([-90, 0, 0]) flare();  // ingress
            translate([0,  plate_h/2 + eps, 0]) rotate([ 90, 0, 0]) flare();  // egress
        }
    }
}

// ============================ sleeve / roof ===========================

module roof() {
    x0 = x_wall_in + leg_t - eps;
    translate([x0, -plate_h/2, plate_t + slot_h])
        cube([plate_w - 2*x0, plate_h, roof_t]);
}

// ============================ NFC =====================================

module nfc_pocket() {
    D = nfc_d + 2*nfc_clear;
    if (with_sleeve)
        // centred on the sleeve's back (roof top)
        translate([plate_w/2, 0, roof_top - nfc_depth])
            cylinder(h=nfc_depth + eps, d=D);
    else {
        // left of the tunnel, circle trimmed between inside wall and tunnel
        xl = x_wall_in + leg_t;
        xr = plate_w/2 - tunnel_od/2;
        intersection() {
            translate([(xl + xr)/2, 0, plate_t - nfc_depth]) cylinder(h=nfc_depth + eps, d=D);
            translate([xl, -plate_h/2, 0]) cube([xr - xl, plate_h, plate_t + 1]);
        }
    }
}

// ============================ assembly ================================

module clip() {
    difference() {
        union() {
            face_plate();
            legs();
            tunnel_body();
            if (with_sleeve) roof();
        }
        tunnel_cut();
        if (with_nfc) nfc_pocket();
    }
}

clip();

echo(str("plate ", plate_w, " x ", plate_h, " x ", plate_t,
         " | inside wall reach ", inside_reach,
         " | spool axis z ", spool_axis_z));
