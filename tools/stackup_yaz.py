"""4 katman stackup'i .kicad_pcb (setup) icine yazar. Kabul: JLC04161H-7628 [V];
siparis oncesi ureticinin yayinladigi degerle dogrulanmali. (pcbnew SWIG BOARD_STACKUP'i sarmiyor.)"""
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8", newline="").read()
assert "(stackup" not in s, "zaten stackup var"
nl = "\r\n" if "\r\n" in s else "\n"
def L(name, *kv):
    return "\t\t\t(layer \"%s\"%s)" % (name, "".join(" (%s %s)" % kv_ for kv_ in kv))
rows = [
    L("F.SilkS", ("type", '"Top Silk Screen"')),
    L("F.Paste", ("type", '"Top Solder Paste"')),
    L("F.Mask", ("type", '"Top Solder Mask"'), ("thickness", "0.01")),
    L("F.Cu", ("type", '"copper"'), ("thickness", "0.035")),
    L("dielectric 1", ("type", '"prepreg"'), ("thickness", "0.2104"), ("material", '"7628"'), ("epsilon_r", "4.4"), ("loss_tangent", "0.02")),
    L("In1.Cu", ("type", '"copper"'), ("thickness", "0.0152")),
    L("dielectric 2", ("type", '"core"'), ("thickness", "1.065"), ("material", '"FR4"'), ("epsilon_r", "4.6"), ("loss_tangent", "0.02")),
    L("In2.Cu", ("type", '"copper"'), ("thickness", "0.0152")),
    L("dielectric 3", ("type", '"prepreg"'), ("thickness", "0.2104"), ("material", '"7628"'), ("epsilon_r", "4.4"), ("loss_tangent", "0.02")),
    L("B.Cu", ("type", '"copper"'), ("thickness", "0.035")),
    L("B.Mask", ("type", '"Bottom Solder Mask"'), ("thickness", "0.01")),
    L("B.Paste", ("type", '"Bottom Solder Paste"')),
    L("B.SilkS", ("type", '"Bottom Silk Screen"')),
    "\t\t\t(copper_finish \"HAL lead-free\")",
    "\t\t\t(dielectric_constraints no)",
]
blok = "\t\t(stackup" + nl + nl.join(rows) + nl + "\t\t)" + nl
k = s.index("(pad_to_mask_clearance", s.index("(setup"))
k = s.rindex(nl, 0, k) + len(nl)
s = s[:k] + blok + s[k:]
open(p, "w", encoding="utf-8", newline="").write(s)
print("yazildi; toplam", round(2*0.01 + 2*0.035 + 2*0.0152 + 2*0.2104 + 1.065, 4), "mm")
