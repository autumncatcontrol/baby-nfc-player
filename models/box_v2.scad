// ============================================================
//  NFC 唱片机外壳 v2  ——  Mac mini 风格，接缝在底部
// ============================================================
SECTION = 0;   // 1 = 剖面预览
OUT_W = 150;   // 外宽
OUT_D = 150;   // 外深
OUT_H = 50;    // 总高（含底板）
R_CORNER = 18;
WALL = 2.4;
TOP_T = 4;     // 顶面实心厚度
BOT_T = 4;     // 底板厚度
GAP = 0.3;

// 马达支架（3MF 实测）
M_HOLE_DX = 23.8;   // 两孔间距
M_HOLE_D  = 1.6;    // M2 自攻导孔
SHAFT_HOLE_D = 5;

// 法兰
FL_D = 50; FL_T = 7;
MAG_D = 11.5; MAG_H = 3.2;
SHAFT_D = 3.2; SHAFT_H = 4.2;
$fn = 64;

module rrect(w, d, r) { offset(r = r) square([w - 2*r, d - 2*r], center = true); }

// ============ 主体（顶面封闭，底部开口）============
module body() {
    H = OUT_H - BOT_T;                 // 46
    difference() {
        linear_extrude(height = H) rrect(OUT_W, OUT_D, R_CORNER);
        // 内腔（从底部往上掏，留顶面 TOP_T）
        translate([0, 0, -1])
            linear_extrude(height = H - TOP_T + 1)
                rrect(OUT_W - 2*WALL, OUT_D - 2*WALL, R_CORNER - WALL);
        // 轴孔
        translate([0, 0, H - TOP_T - 1])
            cylinder(d = SHAFT_HOLE_D, h = TOP_T + 2);
        // 马达支架固定孔（M2 自攻）
        for (x = [-M_HOLE_DX/2, M_HOLE_DX/2])
            translate([x, 0, H - TOP_T - 1])
                cylinder(d = M_HOLE_D, h = TOP_T + 2);
        // 四角螺丝柱孔（M3 自攻）
        for (p = [[-1,-1],[1,-1],[-1,1],[1,1]])
            translate([p[0]*(OUT_W/2 - 8), p[1]*(OUT_D/2 - 8), -1])
                cylinder(d = 2.6, h = BOT_T + 12);
    }
    // 四角螺丝柱（内壁凸起）
    for (p = [[-1,-1],[1,-1],[-1,1],[1,1]])
        translate([p[0]*(OUT_W/2 - 8), p[1]*(OUT_D/2 - 8), 0])
            difference() {
                cylinder(d = 9, h = 10);
                translate([0,0,-1]) cylinder(d = 2.6, h = 12);
            }
}

// ============ 底板 ============
module bottom_plate() {
    difference() {
        linear_extrude(height = BOT_T)
            rrect(OUT_W - 2*GAP, OUT_D - 2*GAP, R_CORNER - GAP);
        for (p = [[-1,-1],[1,-1],[-1,1],[1,1]])
            translate([p[0]*(OUT_W/2 - 8), p[1]*(OUT_D/2 - 8), -1])
                cylinder(d = 3.4, h = BOT_T + 2);
        // 走线孔 / 通风孔
        translate([0, 0, -1]) cylinder(d = 20, h = BOT_T + 2);
    }
}

// ============ 法兰 ============
module flange() {
    difference() {
        cylinder(d = FL_D, h = FL_T);
        translate([0, 0, FL_T - MAG_H]) cylinder(d = MAG_D, h = MAG_H + 1);
        translate([0, 0, -1]) cylinder(d = SHAFT_D, h = SHAFT_H + 1);
        translate([-FL_D/2 - 1, 0, FL_T/2]) rotate([0, 90, 0])
            cylinder(d = 3.0, h = FL_D/2 + 2);
        for (a = [0:60:300]) rotate([0, 0, a + 30])
            translate([FL_D/2 - 7, 0, -1]) cylinder(d = 5, h = FL_T + 2);
    }
}

// ============ 装配预览 ============
module assembly() {
    color("white")  body();
    color("orange") translate([0, 0, -BOT_T]) bottom_plate();
    color("gold")   translate([0, 0, OUT_H - BOT_T + 2]) flange();
    color("skyblue", 0.55) translate([0, 0, OUT_H - BOT_T - 13])
        import("/tmp/stl/mount_3dmodel_id1.stl");
}

if (SECTION == 1) {
    difference() {
        assembly();
        translate([-300, 0, -200]) cube([600, 300, 400]);
    }
} else {
    assembly();
}
