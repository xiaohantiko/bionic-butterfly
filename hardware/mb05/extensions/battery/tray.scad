// Units: mm. Defaults are for a dummy size gauge only.
pack_length = 45;
pack_width = 25;
wall = 1.8;
floor_thickness = 1.6;
side_clearance = 1.25;
rail_height = 3.0;
corner_radius = 2;
inner_length = pack_length + 2 * side_clearance;
inner_width = pack_width + 2 * side_clearance;
outer_length = inner_length + 2 * wall;
outer_width = inner_width + 2 * wall;
$fn = 32;
assert(pack_length >= 25 && pack_width >= 12 && wall >= 1.2 && side_clearance >= 1);
module rounded_box(length,width,height,r) {
    linear_extrude(height=height)
        translate([r,r]) offset(r=r) square([length-2*r,width-2*r]);
}
difference() {
    rounded_box(outer_length,outer_width,floor_thickness+rail_height,corner_radius);
    translate([wall,wall,floor_thickness]) rounded_box(inner_length,inner_width,rail_height+1,corner_radius);
    translate([outer_length-wall-1,wall+1,floor_thickness]) cube([wall+2,inner_width-2,rail_height+1]);
}
