/* Butterfly V0 — envelope study, NOT a flight-qualified mechanism.
   Units: mm. X = left/right; Y = fore/aft (nose = -Y); Z = up.
   All component envelopes are assumptions pending actual part measurement.
   See README.md. Do not scale an existing flying core using this model.
*/

PART = "assembly"; // assembly, exploded, body_exploded, top_shell, bottom_shell,
                   // pcb_placeholder, controller, controller_top, controller_bottom
shell_t = 0.12;     // flight thermoplastic concept only; 0.15 is another concept option
// Set shell_t=0.60 for ground-fit FDM shells. These are NOT flying parts.
flap_angle = 8;     // display only, degrees; NOT a validated motion limit
span = 500;
body_w = 26;
body_l = 80;
body_h = 28;
body_r = 10;
membrane_t = 0.03;  // visual proxy; actual membrane specification is not frozen
controller_t = 2;
controller_w = 130;
controller_l = 85;
controller_h = 30;
explosion = 38;
$fn = 64;

function bezier(a,b,c,d,t) =
    a*pow(1-t,3) + b*3*pow(1-t,2)*t + c*3*(1-t)*t*t + d*t*t*t;
function segment(a,b,c,d,n=20) = [for(i=[0:n-1]) bezier(a,b,c,d,i/n)];
function fore_outline() = concat(
    segment([0,-6],[55,-64],[100,-140],[175,-133]),
    segment([175,-133],[212,-130],[237,-105],[237,-75]),
    segment([237,-75],[222,-37],[125,-4],[44,10]),
    segment([44,10],[20,16],[4,6],[0,-6]));
function hind_outline() = concat(
    segment([0,0],[55,2],[166,11],[187,38]),
    segment([187,38],[206,68],[143,134],[85,107]),
    segment([85,107],[26,96],[5,29],[0,0]));

module rounded_box(size, r) {
    hull() for(x=[-1,1],y=[-1,1],z=[-1,1])
        translate([x*(size.x/2-r),y*(size.y/2-r),z*(size.z/2-r)])
            sphere(r=r);
}

module outer_body() { rounded_box([body_w,body_l,body_h],body_r); }
module inner_body() {
    rounded_box([body_w-2*shell_t,body_l-2*shell_t,body_h-2*shell_t],body_r-shell_t);
}
module root_slots() {
    // Motion clearance is a placeholder; exact mechanism + bellows must be designed.
    for(side=[-1,1]) translate([side*body_w/2,-13,0]) cube([8,20,7],center=true);
}
module body_skin() {
    difference() { outer_body(); inner_body(); root_slots(); }
}
module top_shell() {
    intersection() { body_skin(); translate([0,0,body_h/2]) cube([100,130,body_h],center=true); }
}
module bottom_shell() {
    intersection() { body_skin(); translate([0,0,-body_h/2]) cube([100,130,body_h],center=true); }
}

module pcb_placeholder() {
    // 22 X × 14 Y × 0.4 Z bare board envelope; no routed design or drill pattern.
    cube([22,14,0.4],center=true);
}
module populated_pcb() {
    color("#237768") pcb_placeholder();
    color("#183437") translate([0,0,1.1]) cube([8,8,1.8],center=true);
    color("#dde8e9") for(x=[-8,8]) translate([x,0,0.95]) cube([2.2,5,1.5],center=true);
}
module battery_placeholder() {
    // 2S 90 mAh candidate envelope only, NOT a sourced part or measured dimension.
    color("#b8c4c9") cube([16,25,12],center=true);
    color("#e5c067") translate([0,-11,0]) cube([16.1,2.1,12.1],center=true);
}
module actuator_placeholder() {
    // Each envelope X8 × Y18 × Z17; neither motion nor gears are modelled.
    color("#263a43") cube([8,18,17],center=true);
    color("#91a7aa") translate([0,-1,8.8]) cube([5,5,0.6],center=true);
}
module inside(explode=0) {
    translate([0,13,6.6+explode*0.40]) populated_pcb();
    translate([0,13,-2.5]) battery_placeholder();
    for(side=[-1,1]) translate([side*(4.5+explode*.12),-13,0]) actuator_placeholder();
}
module soft_root_shield(side=1) {
    // Dark flexible root cover visually shields internals; not an engineered bellows.
    color("#273a43") translate([side*(body_w/2-0.25),-13,0])
        difference() {
            rounded_box([4.0,21,9.5],1.8);
            translate([0,0,0]) cube([6,18,2.0],center=true);
        }
}

module planar_line(a,b,w=0.5,h=0.05) {
    hull() for(p=[a,b]) translate([p.x,p.y,0]) cylinder(d=w,h=h,center=true,$fn=12);
}
module polyline(points,w=0.5,h=0.05,closed=false) {
    for(i=[0:len(points)-2]) planar_line(points[i],points[i+1],w,h);
    if(closed) planar_line(points[len(points)-1],points[0],w,h);
}
module wing_panel(points,base) {
    color(base) linear_extrude(height=membrane_t,center=true) polygon(points);
    color("#173f63") polyline(points,0.7,0.09,true);
}
module right_wings() {
    scale([(span/2-body_w/2)/237,1,1]) {
        wing_panel(fore_outline(),"#2f8acf");
        wing_panel(hind_outline(),"#63b5df");
        // Stylized membrane veins, NOT a structural spar specification.
        color("#254b73") {
            for(tip=[[175,-133],[237,-75],[184,-44],[133,-20],[84,-4]])
                polyline(segment([0,-6],[50,-18],tip*.70,tip),0.6,0.11);
            for(tip=[[187,38],[158,98],[85,107],[44,77]])
                polyline(segment([0,0],[45,21],tip*.70,tip),0.6,0.11);
        }
        color("#b8def0") {
            for(p=[[197,-94],[177,-105],[151,-109],[123,-101]])
                translate([p.x,p.y,0.08]) scale([1.5,1,1]) cylinder(d=5,h=.03,$fn=20);
            for(p=[[153,51],[132,72],[105,79]])
                translate([p.x,p.y,0.08]) scale([1.5,1,1]) cylinder(d=4,h=.03,$fn=20);
        }
    }
}
module both_wings(explode=0) {
    for(side=[-1,1]) translate([side*(body_w/2+explode*.7),-13,0])
        rotate([0,-side*flap_angle,0]) scale([side,1,1]) right_wings();
}
module soft_nose(explode=0) {
    // Bonded low-density soft nose concept; material and mass still need trials.
    color("#efd3a5") translate([0,-body_l/2-0.5,1+explode*.1])
        scale([8,3,8]) sphere(r=1);
}

module butterfly(explode=0,show_wings=true) {
    if(show_wings) both_wings(explode);
    color("#dbe7ea") translate([0,0,explode]) top_shell();
    color("#708f9f") translate([0,0,-explode*.7]) bottom_shell();
    inside(explode);
    for(side=[-1,1]) soft_root_shield(side);
    soft_nose(explode);
}

module controller_outer() { rounded_box([controller_w,controller_l,controller_h],12); }
module controller_inner() {
    rounded_box([controller_w-2*controller_t,controller_l-2*controller_t,controller_h-2*controller_t],12-controller_t);
}
module controller_holes() {
    for(x=[-30,30]) translate([x,-2,15]) cylinder(d=24,h=16,center=true);
    translate([-46,-25,15]) cylinder(d=10,h=16,center=true);
    translate([46,-25,15]) cylinder(d=8.5,h=16,center=true);
    // Connector and lens are NOT interchangeable: no airborne camera opening exists.
    translate([0,-controller_l/2, -4]) cube([10,10,4],center=true);
}
module controller_skin() {
    difference() { controller_outer(); controller_inner(); controller_holes(); }
}
module controller_top() {
    intersection() { controller_skin(); translate([0,0,20]) cube([200,200,40],center=true); }
}
module controller_bottom() {
    intersection() { controller_skin(); translate([0,0,-20]) cube([200,200,40],center=true); }
}
module stick() {
    color("#243744") cylinder(d=22,h=3,center=true);
    color("#526877") translate([0,0,4]) cylinder(d=7,h=7,center=true);
    color("#233743") translate([0,0,8]) cylinder(d=16,h=3,center=true);
}
module controller() {
    color("#dbe7ea") controller_top();
    color("#728d9c") controller_bottom();
    for(x=[-30,30]) translate([x,-2,15]) stick();
    color("#e6604e") translate([-46,-25,15]) cylinder(d=9,h=4,center=true);
    color("#52b7b3") translate([46,-25,15]) cylinder(d=7.5,h=3,center=true);
    color("#36a98e") translate([0,-23,14.9]) cylinder(d=3,h=.5,center=true);
    color("#607c8f") translate([0,25,14.9]) linear_extrude(height=.25)
        text("FLUTTER / V0",size=5,halign="center",valign="center",font="Arial");
    // Internal electronics + cell are only volume placeholders.
    color("#267768") translate([0,-3,-1]) cube([69,45,1.6],center=true);
    color("#b9c4c9") translate([0,4,-8]) cube([60,30,7],center=true);
}

if(PART=="assembly") butterfly();
else if(PART=="exploded") butterfly(explosion);
else if(PART=="body_exploded") butterfly(explosion,false);
else if(PART=="top_shell") top_shell();
else if(PART=="bottom_shell") bottom_shell();
else if(PART=="pcb_placeholder") pcb_placeholder();
else if(PART=="controller") controller();
else if(PART=="controller_top") controller_top();
else if(PART=="controller_bottom") controller_bottom();
else assert(false,"Unknown PART");
