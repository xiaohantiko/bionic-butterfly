// Ground motion fixture, mm. No lift measurement or unknown wing-root joint.
// Candidate stationary body envelope ONLY: 20 x 8 x 18 mm.
$fn=40;
PART="assembly"; // base, riser, plate, clamp_bar, assembly, exploded
PLATE_BOTTOM=40;  // adjustable 26..54 mm above desktop; bolt centers z62/94
CLEAR_D=3.5;      // M3 clearance: verify with actual screws and process coupon
SHOW_CANDIDATE=true;

module slot2(a,b,d=CLEAR_D){hull(){translate(a)circle(d=d);translate(b)circle(d=d);}}
module yhole(x,y,z,len=20,d=CLEAR_D){translate([x,y,z])rotate([-90,0,0])cylinder(h=len,d=d);}
module base(){
 difference(){
  translate([-60,0,0])cube([120,100,8]);
  for(x=[-22,22],y=[74,88]){
   translate([x,y,-1])cylinder(h=10,d=CLEAR_D);
   translate([x,y,-.1])cylinder(h=3.3,d=6.5); // underside screw-head recess
  }
 }
}
module gusset(x){
 translate([x,0,0])rotate([90,0,90])linear_extrude(height=6)
 polygon([[66,14],[96,14],[66,118]]);
}
module riser_assembly_coords(){
 difference(){
  union(){
   translate([-38,60,8])cube([76,36,6]);
   translate([-38,60,8])cube([76,6,110]);
   gusset(-38);gusset(32);
  }
  for(x=[-22,22],y=[74,88])translate([x,y,7])cylinder(h=9,d=CLEAR_D);
  for(x=[-26,26],z=[62,94])yhole(x,58,z,11);
  // Rear access for plate clamp nuts and straps; peaked roofs avoid a long bridge.
  for(x=[-16,16])translate([x,67,0])rotate([90,0,0])linear_extrude(height=8)
   polygon([[-6,40],[6,40],[6,102],[0,110],[-6,102]]);
 }
}
module riser(){translate([0,-60,-8])riser_assembly_coords();}
// Flat print plate: local XY=68x80, thickness=6. Assembly face points forward -Y.
module plate(){
 difference(){
  cube([68,80,6]);
  for(x=[8,60])translate([0,0,-1])linear_extrude(height=8)slot2([x,8],[x,68]);
  for(x=[18,50])translate([0,0,-1])linear_extrude(height=8)slot2([x,22],[x,58]);
  // Two strap levels, stationary body only. Use ~2.5mm cable tie/strap.
  for(x=[22,46],y=[35,45])translate([x-1.5,y-3,-1])cube([3,6,8]);
 }
}
module clamp_bar(){
 difference(){
  cube([42,8,4]);
  for(x=[5,37])translate([0,0,-1])linear_extrude(height=6)slot2([x,3],[x,5]);
 }
}
module hardware_preview(ex=0){
 color([.63,.65,.69]){
  for(x=[-26,26],z=[62,94])yhole(x,51-ex,z,20,3);
  for(x=[-16,16])yhole(x,40-2*ex,PLATE_BOTTOM+40,25,3);
  for(x=[-22,22],y=[74,88])translate([x,y,1])cylinder(h=16,d=3);
 }
}
module assembly(ex=0){
 color([.24,.28,.34])base();
 color([.35,.42,.49])riser_assembly_coords();
 color([.16,.61,.65])translate([-34,60-ex,PLATE_BOTTOM])rotate([90,0,0])plate();
 color([.95,.64,.21])translate([-21,46-2*ex,PLATE_BOTTOM+36])rotate([90,0,0])clamp_bar();
 if(SHOW_CANDIDATE)color([1,.46,.15,.58])
  translate([-10,46-1.5*ex,PLATE_BOTTOM+31])cube([20,8,18]);
 hardware_preview(ex);
}
if(PART=="base")base();
else if(PART=="riser")riser();
else if(PART=="plate")plate();
else if(PART=="clamp_bar")clamp_bar();
else if(PART=="exploded")assembly(18);
else assembly();
