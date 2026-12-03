/* Spatial arrangement only — NOT a manufacturing-ready butterfly mechanism.
   The finished PCB cover is imported unchanged: 12 X 30 X 6 mm.
   Two drive-unit and battery envelopes are inherited V0 placeholders, not selected parts.
   X left/right; Y rearward; Z upward. No complete wings are drawn.
   Proven wing geometry, shaft centers, gearing, fastening and CG remain unknown.
*/
VIEW = "assembled"; // assembled or separated
$fn = 48;
separated = VIEW == "separated";
cover_z = -25;
driver_x = 7.4;
driver_z = 10;
driver_tilt = 14; // display pose only, not a linkage or mounting specification
battery_y = 15;
battery_z = -23;

module bar(a,b,r=0.65) {
    hull() { translate(a) sphere(r=r); translate(b) sphere(r=r); }
}
module rigid_chest_frame() {
    // Independent load-path concept, located behind the driver placeholders.
    // No material, section strength or attachment method is specified by these bars.
    color("#2f454f") {
        for(side=[-1,1]) bar([0,11,-2],[side*15.5,11,21],0.8);
        bar([-15.5,11,21],[15.5,11,21],0.5);
        bar([0,11,-2],[0,5.2,-6],0.8);
        bar([0,5.2,-6],[0,5.2,-41],0.7);
    }
}
module driver(side=1) {
    // Original V0 envelope: 8 x 18 x 17 mm, displayed tilted, not an actual servo model.
    color("#375d68") translate([side*driver_x,0,driver_z])
        rotate([0,side*driver_tilt,0]) cube([8,18,17],center=true);
    color("#c0d5d7") translate([side*driver_x,-9.12,driver_z])
        rotate([0,side*driver_tilt,0]) cube([5.7,.25,10.8],center=true);
    // Small shaft and outward arm indicate where a wing-root drive might connect.
    // Their geometry, pivot and travel are NOT engineered or dimensioned interfaces.
    hub_x = side*(driver_x+6*sin(driver_tilt));
    hub_z = driver_z+6*cos(driver_tilt);
    color("#d5aa64") {
        translate([hub_x,-10.3,hub_z]) rotate([90,0,0]) cylinder(r=1.25,h=2.6,center=true);
        bar([hub_x,-11.6,hub_z],[side*21,-11.6,21],0.6);
        translate([side*21,-11.6,21]) rotate([90,0,0]) cylinder(r=1.7,h=1.1,center=true);
    }
    // Attachment hints connect to the independent frame, not to the thin PCB cover.
    color("#66818a") bar([side*driver_x,9,driver_z],[side*driver_x,11,driver_z],0.7);
}
module pcb_cover() {
    // Original CAD Y=-14 endpoint maps upward toward chest; EDA y≈0 interface end.
    // Original CAD Y=+14 maps down toward abdomen tip; EDA y≈28 ANT1 end.
    // Cover is symmetric, but this installation orientation is explicit.
    translate([0,separated?-10:0,cover_z]) rotate([-90,0,0]) translate([0,0,-3]) {
        color("#dce8e6") import("top_thin_02_concept.stl",convexity=10);
        color("#4a6977") import("bottom_thin_02_concept.stl",convexity=10);
    }
}
module board_mount_hints() {
    // Symbolic ties/saddles only. No reliable clips or thin-shell load capacity claimed.
    for(z=[-15,-33]) color("#799298") {
        bar([-7,5.2,z],[7,5.2,z],.45);
        bar([-7,5.2,z],[-7,0,z],.35);
        bar([7,5.2,z],[7,0,z],.35);
    }
}
module battery_cradle() {
    // Separate rear support for V0's battery envelope, not inside the PCB cover.
    yy = battery_y + (separated?13:0);
    color("#ad9270") {
        translate([0,yy,-36.1]) cube([18,13.6,.7],center=true);
        for(x=[-8.7,8.7]) bar([x,yy+6.8,-36.1],[x,yy+6.8,-10],.45);
        bar([-8.7,yy+6.8,-10],[8.7,yy+6.8,-10],.45);
    }
    // Rear-holder to independent spine connection hints; not load-tested brackets.
    if(!separated) color("#6f8389") for(z=[-13,-34],side=[-1,1]) {
        bar([0,5.2,z],[side*9.2,5.2,z],.45);
        bar([side*9.2,5.2,z],[side*9.2,yy+6.8,z],.45);
    }
}
module battery() {
    yy = battery_y + (separated?13:0);
    // Inherited V0 size 16 x 25 x 12 mm: display 25 mm along Z, 12 mm along depth.
    color("#b6bec0") translate([0,yy,battery_z]) cube([16,12,25],center=true);
    color("#d8bd78") translate([0,yy,battery_z+11.3]) cube([16.1,12.1,2.1],center=true);
    // Symbolic external retention band — not included in an actual mass budget.
    color("#bd8c65") translate([0,yy-6.15,battery_z]) cube([16.4,.4,3],center=true);
}
module wires() {
    // Routing arrows represented as short fine paths, not gauge/strain-relief specifications.
    if(!separated) {
        for(side=[-1,1]) color("#c7935f") {
            bar([side*driver_x,-6,1],[side*3,-5,-5],.22);
            bar([side*3,-5,-5],[side*.7,-2,-10.5],.22);
        }
        color("#c47163") {
            bar([2,9,-10.5],[3,5,-7],.22);
            bar([3,5,-7],[0,0,-10.5],.22);
        }
    }
}

rigid_chest_frame();
driver(-1); driver(1);
board_mount_hints();
pcb_cover();
battery_cradle();
battery();
wires();
