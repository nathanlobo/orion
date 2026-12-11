// Orion Humanoid - Mechanical Bracket Visualizer (Spaced Arms & Grippers)
// Scale: 1 unit = 1 meter

// --- Proportions (4-Foot Sleek Build) ---
torso_z = 0.35; shoulder_width = 0.24; waist_width = 0.16; torso_y = 0.12;
pelvis_z = 0.10; pelvis_x = 0.18; pelvis_y = 0.12;
thigh_len = 0.22; thigh_rad_top = 0.045; thigh_rad_bot = 0.035;
shin_len = 0.22; shin_rad_top = 0.035; shin_rad_bot = 0.025;
foot_x = 0.08; foot_y = 0.16; foot_z = 0.04;
upper_arm_len = 0.18; arm_rad_top = 0.035; arm_rad_bot = 0.025;
forearm_len = 0.18; forearm_rad_top = 0.025; forearm_rad_bot = 0.02;
head_rad = 0.07;

$fn = 50;

// --- Structural White Modules ---
module head() {
    color("#FFFFFF") difference() {
        sphere(r=head_rad);
        translate([0, head_rad, 0]) cube([head_rad*2, head_rad, head_rad*2], center=true);
    }
    color("#222222") translate([0, head_rad*0.6, 0]) cube([head_rad*1.4, head_rad*0.5, head_rad*0.6], center=true);
}
module torso() {
    color("#FFFFFF") translate([0, 0, torso_z/2]) hull() {
        translate([0, 0, torso_z/2 - 0.02]) cube([shoulder_width, torso_y, 0.04], center=true);
        translate([0, 0, -torso_z/2 + 0.02]) cube([waist_width, torso_y, 0.04], center=true);
    }
}
module pelvis() {
    color("#FFFFFF") hull() {
        cube([pelvis_x, pelvis_y, pelvis_z], center=true);
        translate([0, 0, -pelvis_z/2]) cube([pelvis_x*0.8, pelvis_y*0.8, 0.02], center=true);
    }
}
module thigh() { color("#FFFFFF") translate([0, 0, -thigh_len/2]) cylinder(h=thigh_len, r1=thigh_rad_bot, r2=thigh_rad_top, center=true); }
module shin() { color("#FFFFFF") translate([0, 0, -shin_len/2]) cylinder(h=shin_len, r1=shin_rad_bot, r2=shin_rad_top, center=true); }
module upper_arm() { color("#FFFFFF") translate([0, 0, -upper_arm_len/2]) cylinder(h=upper_arm_len, r1=arm_rad_bot, r2=arm_rad_top, center=true); }
module forearm() { color("#FFFFFF") translate([0, 0, -forearm_len/2]) cylinder(h=forearm_len, r1=forearm_rad_bot, r2=forearm_rad_top, center=true); }
module foot() {
    color("#222222") translate([0, foot_y/4, -foot_z/2]) hull() {
        cube([foot_x, foot_y, foot_z*0.5], center=true);
        translate([0, -foot_y/4, foot_z/4]) cube([foot_x, foot_y/2, foot_z/2], center=true);
    }
}
module gripper() {
    color("#222222") {
        // Palm base
        translate([0, 0, -0.02]) cube([0.08, 0.03, 0.04], center=true);
        // Left finger
        translate([0.03, 0, -0.06]) cube([0.02, 0.03, 0.06], center=true);
        // Right finger
        translate([-0.03, 0, -0.06]) cube([0.02, 0.03, 0.06], center=true);
    }
}

// --- Red Mechanical Brackets (No visible motors) ---

// 1-DOF: U-Bracket (Knees, Elbows)
module bracket_1dof() {
    color("#DD0000") difference() {
        cube([0.09, 0.07, 0.07], center=true);
        translate([0, 0, -0.02]) cube([0.06, 0.08, 0.08], center=true); // Inner Cutout
    }
    color("#222222") rotate([0,90,0]) cylinder(h=0.1, r=0.012, center=true); // Axle pin
}

// 2-DOF: Double Interlocking Bracket (Ankles, Wrists, Waist, Neck)
module bracket_2dof() {
    color("#DD0000") difference() {
        cube([0.08, 0.08, 0.08], center=true);
        translate([0, 0, -0.02]) cube([0.05, 0.09, 0.09], center=true); // Bottom cutout
        translate([0, 0, 0.02]) cube([0.09, 0.05, 0.09], center=true);  // Top cutout (90 deg offset)
    }
    color("#222222") rotate([0,90,0]) cylinder(h=0.09, r=0.012, center=true);
    color("#222222") rotate([90,0,0]) cylinder(h=0.09, r=0.012, center=true);
}

// 3-DOF: Skeletonized Gimbal Block (Hips, Shoulders)
module bracket_3dof() {
    color("#DD0000") difference() {
        cube([0.09, 0.09, 0.09], center=true);
        cube([0.06, 0.06, 0.11], center=true);
        cube([0.06, 0.11, 0.06], center=true);
        cube([0.11, 0.06, 0.06], center=true);
    }
    color("#222222") rotate([0,90,0]) cylinder(h=0.1, r=0.012, center=true);
    color("#222222") rotate([90,0,0]) cylinder(h=0.1, r=0.012, center=true);
    color("#222222") cylinder(h=0.1, r=0.012, center=true);
}

// --- 30-DOF Assembly Structure ---
module robot_assembly() {
    pelvis();

    // --- CORE ---
    translate([0, 0, pelvis_z/2 + 0.04]) {
        bracket_2dof(); // Waist (2-DOF)
        translate([0, 0, 0.04]) torso();

        translate([0, 0, torso_z + 0.04]) {
            bracket_2dof(); // Neck (2-DOF)
            translate([0, 0, 0.04]) head();
        }
    }

    // --- LEFT LEG ---
    translate([pelvis_x/2 + 0.02, 0, -pelvis_z/2 - 0.04]) {
        bracket_3dof(); // Hip (3-DOF)
        translate([0, 0, -0.04]) thigh();

        translate([0, 0, -thigh_len - 0.08]) {
            bracket_1dof(); // Knee (1-DOF)
            translate([0, 0, -0.04]) shin();

            translate([0, 0, -shin_len - 0.08]) {
                bracket_2dof(); // Ankle (2-DOF)
                translate([0, 0, -0.04]) foot();
            }
        }
    }

    // --- RIGHT LEG ---
    translate([-pelvis_x/2 - 0.02, 0, -pelvis_z/2 - 0.04]) {
        bracket_3dof(); // Hip (3-DOF)
        translate([0, 0, -0.04]) thigh();

        translate([0, 0, -thigh_len - 0.08]) {
            bracket_1dof(); // Knee (1-DOF)
            translate([0, 0, -0.04]) shin();

            translate([0, 0, -shin_len - 0.08]) {
                bracket_2dof(); // Ankle (2-DOF)
                translate([0, 0, -0.04]) foot();
            }
        }
    }

    // --- LEFT ARM (Spaced further out for visibility) ---
    translate([shoulder_width/2 + arm_rad_top + 0.06, 0, pelvis_z/2 + torso_z - arm_rad_top]) {
        bracket_3dof(); // Shoulder (3-DOF)
        translate([0, 0, -0.04]) upper_arm();

        translate([0, 0, -upper_arm_len - 0.08]) {
            bracket_1dof(); // Elbow (1-DOF)
            translate([0, 0, -0.04]) forearm();

            translate([0, 0, -forearm_len - 0.08]) {
                bracket_2dof(); // Wrist (2-DOF)
                translate([0, 0, -0.02]) gripper();
            }
        }
    }

    // --- RIGHT ARM (Spaced further out for visibility) ---
    translate([-shoulder_width/2 - arm_rad_top - 0.06, 0, pelvis_z/2 + torso_z - arm_rad_top]) {
        bracket_3dof(); // Shoulder (3-DOF)
        translate([0, 0, -0.04]) upper_arm();

        translate([0, 0, -upper_arm_len - 0.08]) {
            bracket_1dof(); // Elbow (1-DOF)
            translate([0, 0, -0.04]) forearm();

            translate([0, 0, -forearm_len - 0.08]) {
                bracket_2dof(); // Wrist (2-DOF)
                translate([0, 0, -0.02]) gripper();
            }
        }
    }
}

// --- EXPORT ZONE FOR GAZEBO STLs ---
// Uncomment ONE line at a time, press F6 to render, then press F7 to Export as STL

// head();
// torso();
// pelvis();
// thigh();
// shin();
// foot();
// upper_arm();
// forearm();
// gripper();

// Leave this uncommented if you just want to view the full assembly:
robot_assembly();
