use <box_v2.scad>
color("white")  body();                                   // 0..46
color("orange") translate([0, 0, -26]) bottom_plate();     // 底板下拉
color("gold")   translate([0, 0, 78])  flange();           // 法兰上拉
color("skyblue", 0.7) translate([0, 0, 29])
    import("/tmp/stl/mount_3dmodel_id1.stl");              // 马达支架（示意）
