// ============================================================
//  NFC 唱片机外壳 v1  ——  Mac mini 风格
//  改参数即可重新生成
// ============================================================

// ---------- 外壳 ----------
OUT_W    = 150;    // 外宽
OUT_D    = 150;    // 外深
OUT_H    = 50;     // 总高
R_CORNER = 18;     // 圆角半径（Mac mini 感）
WALL     = 2.4;    // 壁厚
FLOOR    = 3;      // 底板厚

// ---------- 顶板 ----------
TOP_T    = 4;      // 顶板厚
TOP_GAP  = 0.3;    // 顶板与主体间隙
RABBET   = 4;      // 顶部沉台宽度（顶板搭在这里）

// ---------- 马达支架（来自 3MF 实测）----------
MOTOR_HOLE_DX = 11.9*2;   // 两孔间距 23.8
MOTOR_HOLE_D  = 2.6;      // Ø2.6（M2）
SHAFT_HOLE_D  = 5;        // 轴穿出孔

// ---------- 法兰 ----------
FL_D     = 50;     // 法兰直径
FL_T     = 7;      // 法兰总厚
MAG_D    = 11.5;   // 磁铁坑直径（放 Ø10 磁铁）
MAG_H    = 3.2;    // 磁铁坑深度
SHAFT_D  = 3.2;    // 轴孔
SHAFT_H  = 4.2;    // 轴孔深
SETSCREW_D = 3.0;  // 顶丝孔

$fn = 64;

// 圆角矩形（2D）
module rrect(w, d, r) {
    offset(r = r) square([w - 2*r, d - 2*r], center = true);
}

// ================= 主体 =================
module body() {
    difference() {
        // 外形（底部起，开口朝上）
        linear_extrude(height = OUT_H)
            rrect(OUT_W, OUT_D, R_CORNER);

        // 内腔
        translate([0, 0, FLOOR])
        linear_extrude(height = OUT_H - FLOOR + 1)
            rrect(OUT_W - 2*WALL, OUT_D - 2*WALL, R_CORNER - WALL);

        // 顶部沉台（顶板嵌进去，齐平）
        translate([0, 0, OUT_H - TOP_T])
        linear_extrude(height = TOP_T + 1)
            difference() {
                rrect(OUT_W - 2*(WALL - 0.0) + 2*WALL, OUT_D + 0, R_CORNER) ; // 占位，下面覆盖
                rrect(OUT_W - 2*(RABBET), OUT_D - 2*(RABBET), R_CORNER - RABBET);
            }
    }
}

// 更干净的沉台实现
module body2() {
    difference() {
        linear_extrude(height = OUT_H) rrect(OUT_W, OUT_D, R_CORNER);
        // 内腔
        translate([0, 0, FLOOR])
            linear_extrude(height = OUT_H) rrect(OUT_W-2*WALL, OUT_D-2*WALL, R_CORNER-WALL);
        // 沉台：把顶部一圈外扩 0（即整个顶面去掉 TOP_T 深，留 RABBET 宽的边）
        translate([0, 0, OUT_H - TOP_T])
            linear_extrude(height = TOP_T + 0.1)
                difference() {
                    rrect(OUT_W - 2*0.05, OUT_D - 2*0.05, R_CORNER - 0.05);
                    rrect(OUT_W - 2*RABBET, OUT_D - 2*RABBET, R_CORNER - RABBET);
                }
    }
}

// ================= 顶板 =================
module top_plate() {
    difference() {
        linear_extrude(height = TOP_T)
            rrect(OUT_W - 2*RABBET - 2*TOP_GAP, OUT_D - 2*RABBET - 2*TOP_GAP, R_CORNER - RABBET);
        // 轴孔
        translate([0, 0, -1]) cylinder(d = SHAFT_HOLE_D, h = TOP_T + 2);
        // 马达支架两孔
        for (x = [-MOTOR_HOLE_DX/2, MOTOR_HOLE_DX/2])
            translate([x, 0, -1]) cylinder(d = MOTOR_HOLE_D, h = TOP_T + 2);
        // 四角固定孔（M3）
        for (p = [[-1,-1],[1,-1],[-1,1],[1,1]])
            translate([p[0]*(OUT_W/2 - 10), p[1]*(OUT_D/2 - 10), -1])
                cylinder(d = 3.2, h = TOP_T + 2);
    }
}

// ================= 法兰 =================
module flange() {
    difference() {
        cylinder(d = FL_D, h = FL_T);
        // 顶部磁铁坑
        translate([0, 0, FL_T - MAG_H])
            cylinder(d = MAG_D, h = MAG_H + 1);
        // 底部轴孔
        translate([0, 0, -1])
            cylinder(d = SHAFT_D, h = SHAFT_H + 1);
        // 侧向顶丝孔
        translate([-FL_D/2 - 1, 0, FL_T/2])
            rotate([0, 90, 0]) cylinder(d = SETSCREW_D, h = FL_D/2 + 2);
        // 减重孔
        for (a = [0:60:300])
            rotate([0, 0, a + 30])
                translate([FL_D/2 - 8, 0, -1])
                    cylinder(d = 5, h = FL_T + 2);
    }
}

// ================= 布局（打印用）=================
module layout() {
    // 主体
    body2();
    // 顶板放在旁边
    translate([OUT_W/2 + 20 + (OUT_W - 2*RABBET)/2, 0, 0])
        top_plate();
    // 两个法兰
    translate([0, -(OUT_D/2 + FL_D/2 + 15), 0]) flange();
    translate([FL_D + 15, -(OUT_D/2 + FL_D/2 + 15), 0]) flange();
}

// 预览：全部拼在一起看装配关系
// layout();
body2();
color("lightblue") translate([0,0,OUT_H - TOP_T]) top_plate();
color("gold") translate([0,0,OUT_H + 2]) flange();
