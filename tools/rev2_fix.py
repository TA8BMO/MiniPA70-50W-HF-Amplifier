"""Rev2 semasinda: ERC'nin buldugu bosta etiket/no-connect/tel artiklarini siler,
etiketleri koordinata gore yeniden adlandirir, etiket <-> no_connect donusumu yapar.

Kullanim: python -I rev2_fix.py <sch> <erc.json>
"""
import json
import re
import sys
import uuid

SCH, ERC = sys.argv[1], sys.argv[2]
txt = open(SCH, encoding="utf-8").read()
erc = json.load(open(ERC, encoding="utf-8"))
TOL = 0.03

RELABEL = [  # (x, y, eski, yeni)
    (589.28, 144.78, "K1_GATE", "TX_IN_EN"),
    (589.28, 152.4, "LVL2", "BAND1"),
    (589.28, 157.48, "GND", "BAND2"),
    (589.28, 160.02, "GND", "BAND3"),
    (589.28, 162.56, "GND", "BAND4"),
    (609.6, 152.4, "K4_LO", "KB1_LO"),
    (640.08, 212.09, "SR_LATCH", "SR_RCLK"),
    (591.82, 361.95, "RF_DET", "REF_2V5"),
    (591.82, 356.87, "REF_RF", "TEMP_H"),
    (607.06, 359.41, "RF_PRESENT_n", "FAULT_n"),
    (85.09, 46.99, "AMP_IN", "EQ_OUT"),
    (699.77, 476.25, "P2_OUT", "P1_OUT"),
    (720.09, 476.25, "P2_OUT", "P1_OUT"),
    (139.7, 205.74, "BIAS_TOP", "BT_A"),
    (204.47, 191.77, "BIAS_TOP", "BT_B"),
]
NC_TO_LABEL = [(609.6, 157.48, "KB2_LO"), (609.6, 160.02, "KB3_LO"), (609.6, 162.56, "KB4_LO")]
LABEL_TO_NC = [(660.4, 209.55, "BAND5"), (660.4, 214.63, "LVL2"), (660.4, 222.25, "SR_CASC")]

LABEL_RE = re.compile(r'\n\t\(label "([^"]*)"\n\t\t\(at ([\d.\-]+) ([\d.\-]+) (\d+)\).*?\n\t\)', re.S)
NC_RE = re.compile(r'\n\t\(no_connect\n\t\t\(at ([\d.\-]+) ([\d.\-]+)\)\n\t\t\(uuid "[^"]+"\)\n\t\)')
WIRE_RE = re.compile(r'\n\t\(wire\n\t\t\(pts\n\t\t\t\(xy ([\d.\-]+) ([\d.\-]+)\) \(xy ([\d.\-]+) ([\d.\-]+)\)\n\t\t\).*?\n\t\)', re.S)


def near(a, b):
    return abs(a - b) < TOL


dead_labels, dead_nc, dead_wire_pts = [], [], []
for sh in erc["sheets"]:
    for v in sh["violations"]:
        for it in v["items"]:
            x, y = it["pos"]["x"] * 100, it["pos"]["y"] * 100
            if v["type"] == "label_dangling":
                dead_labels.append((re.search(r"'([^']*)'", it["description"]).group(1), x, y))
            elif v["type"] == "no_connect_dangling":
                dead_nc.append((x, y))
            elif v["type"] == "unconnected_wire_endpoint":
                dead_wire_pts.append((x, y))
            elif v["type"] == "isolated_pin_label":
                name = re.search(r"'([^']*)'", it["description"]).group(1)
                if name == "REF_RF" and not (near(x, 591.82) and near(y, 356.87)):  # yalniz R61 artigi
                    dead_labels.append((name, x, y))

stats = {"etiket_silindi": 0, "nc_silindi": 0, "tel_silindi": 0, "yeniden_ad": 0, "nc->etiket": 0, "etiket->nc": 0}
used = set()


def nc_block(x, y):
    return f'\n\t(no_connect\n\t\t(at {x:g} {y:g})\n\t\t(uuid "{uuid.uuid4()}")\n\t)'


def label_block(name, x, y, angle):
    just = "left bottom" if angle == 0 else "right bottom"
    return (f'\n\t(label "{name}"\n\t\t(at {x:g} {y:g} {angle})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n'
            f'\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n\t\t(uuid "{uuid.uuid4()}")\n\t)')


def label_fn(m):
    name, x, y = m.group(1), float(m.group(2)), float(m.group(3))
    for i, (dn, dx, dy) in enumerate(dead_labels):
        if dn == name and near(dx, x) and near(dy, y):   # ust uste yigilmis kopyalarin hepsi
            used.add(i)
            stats["etiket_silindi"] += 1
            return ""
    for rx, ry, old, new in RELABEL:
        if near(rx, x) and near(ry, y) and name == old:
            stats["yeniden_ad"] += 1
            return m.group(0).replace(f'(label "{old}"', f'(label "{new}"', 1)
    for lx, ly, old in LABEL_TO_NC:
        if near(lx, x) and near(ly, y) and name == old:
            stats["etiket->nc"] += 1
            return nc_block(lx, ly)
    return m.group(0)


def nc_fn(m):
    x, y = float(m.group(1)), float(m.group(2))
    for nx, ny, name in NC_TO_LABEL:
        if near(x, nx) and near(y, ny):
            stats["nc->etiket"] += 1
            return label_block(name, nx, ny, 0)
    if any(near(x, dx) and near(y, dy) for dx, dy in dead_nc):
        stats["nc_silindi"] += 1
        return ""
    return m.group(0)


def wire_fn(m):
    pts = [(float(m.group(1)), float(m.group(2))), (float(m.group(3)), float(m.group(4)))]
    if any(near(px, dx) and near(py, dy) for px, py in pts for dx, dy in dead_wire_pts):
        stats["tel_silindi"] += 1
        return ""
    return m.group(0)


txt = LABEL_RE.sub(label_fn, txt)
txt = NC_RE.sub(nc_fn, txt)
txt = WIRE_RE.sub(wire_fn, txt)
open(SCH, "w", encoding="utf-8").write(txt)
print(stats)
print("ERC artik etiket:", len(dead_labels), "silinen:", len(used))
missing = [d for i, d in enumerate(dead_labels) if i not in used]
print("silinemeyen artik etiketler:", missing if missing else "yok")
