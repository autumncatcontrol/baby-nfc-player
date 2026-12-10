// ============================================================
//  NFC 唱片机外壳 v3
//  布局：马达居中 / PN532 吊在顶板下偏后 28mm / 按钮顶面右侧
//        ESP32+驱动+面包板 在盒内前部（用围边固定）
// ============================================================
VIEW = 0;   // 0=全部装配  1=仅主体  2=仅底板  3=仅法兰  4=分解图  5=仅马达支架
SECTION = 0;
OUT_W = 150; OUT_D = 150; OUT_H = 50;
R_CORNER = 18; WALL = 2.4; TOP_T = 4; BOT_T = 4; GAP = 0.3;

// ---- 马达支架（3MF 实测）----
M_HOLE_DX = 23.8; M_HOLE_D = 1.6; SHAFT_HOLE_D = 5;

// ---- PN532（吊装在顶板下，需实测孔距）----
PN_OFFSET_Y = -28;      // 距中心 28mm（向后）
PN_HOLE_DX  = 32;       // ← 待实测：两个安装孔的间距
PN_HOLE_DY  = 0;
PN_HOLE_D   = 1.6;      // M2 自攻

// ---- 按钮（顶面，靠右）----
BTN_X = 55; BTN_Y = 40;
BTN_HOLE_D = 24.2;      // 24mm 街机按钮
BTN_PCB_W = 30; BTN_PCB_D = 30;   // ← 待实测：按钮自带小板尺寸
BTN_PCB_HOLE_DX = 26;   // ← 待实测
BTN_PCB_HOLE_D  = 1.6;

// ---- USB-C（底面右侧）----
USBC_X = 55; USBC_Y = 0;
USBC_W = 9.4; USBC_H = 3.6;       // C 口开孔
USBC_SCREW_DX = 20;               // 面板座两螺丝孔间距 ← 待实测
USBC_SCREW_D = 1.6;

// ---- 内部围边（放面包板等）----
TRY_X = 0; TRY_Y = 42;            // 围边中心
TRY_W = 120; TRY_D = 55;          // 围边外形
TRY_H = 6; TRY_T = 1.6;           // 高 6mm，壁厚 1.6

// ---- 法兰 ----
FL_D = 50; FL_T = 7; MAG_D = 11.5; MAG_H = 3.2;
SHAFT_D = 3.2; SHAFT_H = 4.2;
$fn = 64;

module rrect(w, d, r) { offset(r = r) square([w - 2*r, d - 2*r], center = true); }

// ================= 主体 =================
module body() {
    H = OUT_H - BOT_T;
    difference() {
        union() {
            linear_extrude(height = H) rrect(OUT_W, OUT_D, R_CORNER);
        }
        // 内腔
        translate([0, 0, -1])
            linear_extrude(height = H - TOP_T + 1)
                rrect(OUT_W - 2*WALL, OUT_D - 2*WALL, R_CORNER - WALL);
        // 轴孔
        translate([0, 0, H - TOP_T - 1]) cylinder(d = SHAFT_HOLE_D, h = TOP_T + 2);
        // 马达支架孔
        for (x = [-M_HOLE_DX/2, M_HOLE_DX/2])
            translate([x, 0, H - TOP_T - 1]) cylinder(d = M_HOLE_D, h = TOP_T + 2);
        // PN532 吊装孔（顶板下）
        for (x = [-PN_HOLE_DX/2, PN_HOLE_DX/2])
            translate([x, PN_OFFSET_Y + PN_HOLE_DY, H - TOP_T - 1])
                cylinder(d = PN_HOLE_D, h = TOP_T + 2);
        // 按钮孔（顶面）
        translate([BTN_X, BTN_Y, H - TOP_T - 1])
            cylinder(d = BTN_HOLE_D, h = TOP_T + 2);
        // 按钮小板固定孔
        for (x = [-BTN_PCB_HOLE_DX/2, BTN_PCB_HOLE_DX/2])
            translate([BTN_X + x, BTN_Y, H - TOP_T - 1])
                cylinder(d = BTN_PCB_HOLE_D, h = TOP_T + 2);
        // 四角螺丝孔
        for (p = [[-1,-1],[1,-1],[-1,1],[1,1]])
            translate([p[0]*(OUT_W/2 - 8), p[1]*(OUT_D/2 - 8), -1])
                cylinder(d = 2.6, h = BOT_T + 12);
    }
    // 四角螺丝柱
    for (p = [[-1,-1],[1,-1],[-1,1],[1,1]])
        translate([p[0]*(OUT_W/2 - 8), p[1]*(OUT_D/2 - 8), 0])
            difference() {
                cylinder(d = 9, h = 10);
                translate([0,0,-1]) cylinder(d = 2.6, h = 12);
            }
    // 内部围边（放面包板/ESP32）
    translate([TRY_X, TRY_Y, 0])
        difference() {
            linear_extrude(height = TRY_H) rrect(TRY_W, TRY_D, 6);
            translate([0,0,-1]) linear_extrude(height = TRY_H + 2)
                rrect(TRY_W - 2*TRY_T, TRY_D - 2*TRY_T, 5);
        }
    // 按钮支撑环（在顶面内侧，增加强度）
    translate([BTN_X, BTN_Y, H - TOP_T - 4])
        difference() {
            cylinder(d = BTN_HOLE_D + 10, h = 4);
            translate([0,0,-1]) cylinder(d = BTN_HOLE_D, h = 6);
        }
}

// ================= 底板 =================
module bottom_plate() {
    difference() {
        linear_extrude(height = BOT_T) rrect(OUT_W - 2*GAP, OUT_D - 2*GAP, R_CORNER - GAP);
        // 固定孔
        for (p = [[-1,-1],[1,-1],[-1,1],[1,1]])
            translate([p[0]*(OUT_W/2 - 8), p[1]*(OUT_D/2 - 8), -1])
                cylinder(d = 3.4, h = BOT_T + 2);
        // USB-C 口（右侧）
        translate([USBC_X, USBC_Y, -1])
            cube([USBC_W, USBC_H, BOT_T + 2], center = true);
        // USB-C 面板座螺丝孔
        for (y = [-USBC_SCREW_DX/2, USBC_SCREW_DX/2])
            translate([USBC_X, USBC_Y + y, -1]) cylinder(d = USBC_SCREW_D, h = BOT_T + 2);
        // 散热/走线孔
        translate([-30, -20, -1]) cylinder(d = 18, h = BOT_T + 2);
    }
}

// ================= 法兰 =================
module flange() {
    difference() {
        cylinder(d = FL_D, h = FL_T);
        translate([0, 0, FL_T - MAG_H]) cylinder(d = MAG_D, h = MAG_H + 1);
        translate([0, 0, -1]) cylinder(d = SHAFT_D, h = SHAFT_H + 1);
        translate([-FL_D/2 - 1, 0, FL_T/2]) rotate([0, 90, 0]) cylinder(d = 3.0, h = FL_D/2 + 2);
        for (a = [0:60:300]) rotate([0, 0, a + 30])
            translate([FL_D/2 - 7, 0, -1]) cylinder(d = 5, h = FL_T + 2);
    }
}

// ================= 预览 =================
module assembly() {
    color("white")  body();
    color("orange") translate([0, 0, -BOT_T]) bottom_plate();
    color("gold")   translate([0, 0, OUT_H - BOT_T + 3]) flange();
    color("skyblue", 0.6) translate([0, 0, 29]) import("/tmp/stl/mount_3dmodel_id1.stl");
    color("crimson", 0.6) translate([0, PN_OFFSET_Y, OUT_H - BOT_T - 6])
        cube([40, 40, 5], center = true);
}

if (VIEW == 1) {
    body();
} else if (VIEW == 2) {
    bottom_plate();
} else if (VIEW == 3) {
    flange();
} else if (VIEW == 4) {
    color("white")  body();
    color("orange") translate([0, 0, -30]) bottom_plate();
    color("gold")   translate([0, 0, OUT_H - BOT_T + 32]) flange();
    color("skyblue", 0.6) translate([0, 0, 29]) import("/tmp/stl/mount_3dmodel_id1.stl");
} else if (VIEW == 5) {
    import("/tmp/stl/mount_3dmodel_id1.stl");
} else {
    if (SECTION == 1) {
        difference() { assembly(); translate([-300, 0, -200]) cube([600, 300, 400]); }
    } else if (SECTION == 2) {
        difference() { assembly(); translate([-300, -300, 30]) cube([600, 600, 300]); }
    } else {
        assembly();
    }
}
