// Parametric enclosure for the Rack Power Monitor prototype.
// Board: 110 x 78 x 1.6 mm. Print lid and base separately.

board_x = 110;
board_y = 78;
board_z = 1.6;
wall = 2.4;
clearance = 0.6;
standoff_h = 6;
lid_h = 16;
base_h = 10;

inner_x = board_x + 2 * clearance;
inner_y = board_y + 2 * clearance;
outer_x = inner_x + 2 * wall;
outer_y = inner_y + 2 * wall;

module standoff(x, y) {
  translate([x, y, wall])
    difference() {
      cylinder(h = standoff_h, d = 6.2, $fn = 32);
      cylinder(h = standoff_h + 0.2, d = 3.2, $fn = 32);
    }
}

module base() {
  difference() {
    cube([outer_x, outer_y, base_h]);
    translate([wall, wall, wall])
      cube([inner_x, inner_y, base_h]);
    // USB-C opening
    translate([-0.1, wall + 18, wall + standoff_h - 1])
      cube([wall + 0.2, 12, 8]);
    // CT jack openings
    translate([outer_x - wall - 0.1, wall + 48, wall + standoff_h])
      cube([wall + 0.2, 10, 8]);
    translate([outer_x - wall - 0.1, wall + 60, wall + standoff_h])
      cube([wall + 0.2, 10, 8]);
    // AC adapter terminal opening
    translate([wall + 8, -0.1, wall + standoff_h])
      cube([16, wall + 0.2, 10]);
  }
  standoff(wall + clearance + 5, wall + clearance + 5);
  standoff(wall + clearance + 105, wall + clearance + 5);
  standoff(wall + clearance + 5, wall + clearance + 73);
  standoff(wall + clearance + 92, wall + clearance + 8);
}

module lid() {
  difference() {
    cube([outer_x, outer_y, lid_h]);
    translate([wall, wall, -0.1])
      cube([inner_x, inner_y, lid_h - wall + 0.1]);
    // OLED window
    translate([wall + 70, wall + 20, lid_h - wall - 0.1])
      cube([28, 16, wall + 0.2]);
  }
}

base();
translate([outer_x + 8, 0, 0]) lid();
