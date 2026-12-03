// Butterfly V2 — ground process trials only. Units: mm.
// These are NOT flight shells or load-bearing wing joints.
PART = "overview"; // plate, tray, gauge, overview
T = 0.4;
WALL = 0.45;
$fn = 64;

module rounded_rectangle(x,y,r) {
    hull() for(a=[-1,1],b=[-1,1])
        translate([a*(x/2-r),b*(y/2-r)]) circle(r=r);
}
module plate(t) {
    assert(t>0);
    linear_extrude(t) rounded_rectangle(30,10,1);
}
module tray(w) {
    assert(w>0 && w<1);
    difference() {
        linear_extrude(4) rounded_rectangle(30,12,1.2);
        translate([0,0,0.4]) linear_extrude(4)
            rounded_rectangle(30-2*w,12-2*w,1.2-w);
    }
}
module gauge() {
    // Viewed from above, notch is at the near/negative-Y edge.
    // Columns left to right: nominal rod 0.8, 1.0, 1.2, 1.5 mm.
    // Rows near to far: hole diameter compensation +0.0, +0.1, +0.2 mm.
    rods=[0.8,1.0,1.2,1.5];
    difference() {
        linear_extrude(2) rounded_rectangle(64,26,2);
        for(c=[0:3],r=[0:2])
            translate([-24+c*16,-8+r*8,-0.1]) cylinder(d=rods[c]+r*0.1,h=2.2);
        translate([0,-13,-0.1]) cylinder(d=3,h=2.2);
    }
}
if(PART=="plate") plate(T);
else if(PART=="tray") tray(WALL);
else if(PART=="gauge") gauge();
else if(PART=="overview") {
    for(i=[0:2]) {
        translate([-37+i*37,27,0]) color("#548c9b") plate([0.4,0.6,0.8][i]);
        translate([-37+i*37,7,0]) color("#d3b27b") tray([0.45,0.6,0.8][i]);
    }
    translate([0,-25,0]) color("#52667d") gauge();
} else assert(false,"Unknown PART");
