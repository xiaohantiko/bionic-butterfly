/* Slim controller PCB protective cover — CONCEPT ONLY.
   Not a smaller complete butterfly; excludes battery and wing actuators.
   Units mm. X width, Y length, Z height from the cover floor.
   Thin shell is an ideal 0.2 mm film geometry, not a direct FDM instruction.
   Ground-fit version uses 0.6 mm walls and preserves the outer envelope.
   No validated latch, insulation, strain relief or joint is modelled.
*/
PART = "assembled"; // assembled, exploded, section, top, bottom, pcb
wall = 0.2;
pcb_w = 10;
pcb_l = 28;
pcb_t = 0.4;
cover_w = pcb_w + 2;
cover_l = pcb_l + 2;
cover_h = 6;
corner_r = 1.2;
split_z = 3;
pcb_bottom = 2.8;
component_h = 2.05; // each side, occupancy envelope, not actual component heights
wire_w = 2.4;
wire_h = 1.0;
wire_r = 0.30;
explosion = 5.5;
$fn = 72;

assert(wall > 0 && wall < corner_r);
assert(abs(pcb_bottom + pcb_t/2 - cover_h/2) < 0.001,
       "PCB must remain vertically centered for this clearance concept");
assert(pcb_bottom-component_h > wall, "Bottom component envelope reaches shell");
assert(pcb_bottom+pcb_t+component_h < cover_h-wall,
       "Top component envelope reaches shell");

module round_rect(w,l,r) {
    hull() for(x=[-1,1],y=[-1,1])
        translate([x*(w/2-r),y*(l/2-r)]) circle(r=r);
}
module outer() {
    linear_extrude(height=cover_h) round_rect(cover_w,cover_l,corner_r);
}
module inner() {
    translate([0,0,wall]) linear_extrude(height=cover_h-2*wall)
        round_rect(cover_w-2*wall,cover_l-2*wall,corner_r-wall);
}
module wire_exit_cuts() {
    // Small rounded end slots centered on the shell joint. Their centers are
    // occupied by wires in use; the PCB remains inside the outer cover.
    // Insulating/strain-relief insert is deliberately NOT claimed as complete.
    for(side=[-1,1]) translate([0,side*cover_l/2,split_z])
        rotate([90,0,0]) linear_extrude(height=3,center=true)
            round_rect(wire_w,wire_h,wire_r);
}
module skin() {
    difference() { outer(); inner(); wire_exit_cuts(); }
}
module top() {
    intersection() {
        skin();
        translate([-cover_w,-cover_l,split_z]) cube([2*cover_w,2*cover_l,cover_h]);
    }
}
module bottom() {
    intersection() {
        skin();
        translate([-cover_w,-cover_l,-0.1]) cube([2*cover_w,2*cover_l,split_z+0.1]);
    }
}
module pcb() {
    // No mounting holes or actual routing. Datum is bottom of board at z=2.8.
    translate([-pcb_w/2,-pcb_l/2,pcb_bottom]) cube([pcb_w,pcb_l,pcb_t]);
}
module populated_proxy() {
    color("#286c63") pcb();
    // Deliberately generic envelope blocks; no claim these are the final layout.
    color("#243640") translate([-3.5,-8.5,pcb_bottom+pcb_t]) cube([7,7,component_h]);
    color("#476675") translate([-3.5,3.5,pcb_bottom+pcb_t]) cube([3,6,1.65]);
    color("#e0bd72") translate([1.0,3.5,pcb_bottom+pcb_t]) cube([2.4,6,1.1]);
    color("#304956") translate([-3.5,-4,pcb_bottom-component_h]) cube([7,8,component_h]);
    // Flat gold endpoint pads for visual orientation only.
    color("#e3bf73") for(y=[-1,1],x=[-1,0,1])
        translate([x*2.2-.65,y*(pcb_l/2-1.8)-.7,pcb_bottom+pcb_t]) cube([1.3,1.4,.03]);
}
module component_envelopes() {
    color([0.35,0.6,0.72,0.20]) {
        translate([-pcb_w/2,-pcb_l/2,pcb_bottom-component_h])
            cube([pcb_w,pcb_l,component_h]);
        translate([-pcb_w/2,-pcb_l/2,pcb_bottom+pcb_t])
            cube([pcb_w,pcb_l,component_h]);
    }
}
module wire_proxies() {
    for(side=[-1,1],x=[-0.7,0,0.7])
        color(x < 0 ? "#d98768" : x > 0 ? "#465a65" : "#bba56c")
            translate([x,side*(cover_l/2+1.2),split_z])
                rotate([90,0,0]) cylinder(d=.34,h=3.0,center=true,$fn=20);
}
module assembly(explode=0) {
    color("#dce8e6") translate([0,0,explode]) render(convexity=10) top();
    color("#4a6977") translate([0,0,-explode]) render(convexity=10) bottom();
    populated_proxy();
    if(explode==0) wire_proxies();
}
module section() {
    // Longitudinal half-cut is a QA view only. The delivered shells have no large window.
    module halfcut() {
        intersection() {
            children();
            translate([-cover_w,-cover_l,-1]) cube([cover_w,2*cover_l,cover_h+2]);
        }
    }
    color("#dce8e6") render(convexity=10) halfcut() top();
    color("#4a6977") render(convexity=10) halfcut() bottom();
    color("#286c63") render(convexity=10) halfcut() pcb();
    // Solid pale blocks show the full assumed 2.05 mm height envelope, not real ICs.
    color("#c4cbd2") render(convexity=10) halfcut() {
        translate([-pcb_w/2,-pcb_l/2,pcb_bottom-component_h]) cube([pcb_w,pcb_l,component_h]);
        translate([-pcb_w/2,-pcb_l/2,pcb_bottom+pcb_t]) cube([pcb_w,pcb_l,component_h]);
    }
}

if(PART=="assembled") assembly();
else if(PART=="exploded") assembly(explosion);
else if(PART=="section") section();
else if(PART=="top") top();
else if(PART=="bottom") bottom();
else if(PART=="pcb") pcb();
else assert(false, "Unknown PART");
