"""Karti netliste esitler: ped aglari, degerler ve eksik parcalar (25 Ara. 2026 incelemesi).

Kullanim: python -I kart_guncelle.py <kart.kicad_pcb> <netlist.net> <KiCad footprints klasoru> [minipa70.pretty]
- Kart ag adlari bastaki "/" olmadan tutulur (build_pcb.py ile ayni).
- Degeri degisen parcalar netlistteki degeri alir.
- Kartta olmayan parca kutuphaneden yuklenir ve HEDEF'teki pede en yakin bos yere (alt yuz) konur.
- Agi degisen pedlere bagli eski yollar silinir; yeniden cizilecek aglar cikti sonunda listelenir.
"""
import math
import re
import sys

import pcbnew

mm = pcbnew.FromMM
T = pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))  # noqa: E731

b = pcbnew.LoadBoard(sys.argv[1])
s = open(sys.argv[2], encoding="utf-8").read()
KLIB = sys.argv[3]

comps = {}
for m in re.finditer(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)', s):
    comps[m.group(1)] = (m.group(2), m.group(3))
pinnet = {}
for name, body in re.findall(r'\(name "([^"]+)"\)(.*?)\n\t\t\)', s, re.S):
    for r, p in re.findall(r'ref "([^"]+)"\)\s*\(pin "([^"]+)"', body):
        pinnet[(r, p)] = name.lstrip("/")

HEDEF = {  # yeni parca -> yanina konacagi (ref, ped)
    "C42": ("J4", "1"), "C43": ("J4", "2"), "C44": ("A1", "19"), "C45": ("A1", "20"),
    "C46": ("T2", "2"), "C47": ("T2", "2"), "C48": ("Q10", "2"), "C49": ("T2", "4"),
    "R82": ("U9", "4"), "C50": ("U9", "4"), "R83": ("U15", "1"),
}

fp = {f.GetReference(): f for f in b.Footprints()}


def netobj(ad):
    n = b.FindNet(ad)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, ad)
        b.Add(n)
    return n


def bos_mu(f):
    """f'nin courtyard'u ayni yuzdeki courtyard'larla, pedleri yabanci ped/yol/via ile cakisiyor mu."""
    f.BuildCourtyardCaches()
    lay = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
    cy = f.GetCourtyard(lay).BBox()
    cy.Inflate(mm(0.25))
    kenar = b.GetBoardEdgesBoundingBox()
    kenar.Inflate(-mm(0.8))
    if not (kenar.Contains(cy.GetOrigin()) and kenar.Contains(cy.GetEnd())):
        return False
    for g in b.Footprints():
        if g.GetReference() == f.GetReference():  # SWIG vekilleri: "is" calismaz
            continue
        if g.IsFlipped() == f.IsFlipped() and g.GetCourtyard(lay).BBox().Intersects(cy):
            return False
        for p in g.Pads():
            if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) and p.GetBoundingBox().Intersects(cy):
                return False
    cu = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu
    for t in b.GetTracks():
        if (t.GetClass() == "PCB_VIA" or t.GetLayer() == cu) and t.GetBoundingBox().Intersects(cy):
            for p in f.Pads():
                if t.GetEffectiveShape(cu).Collide(p.GetEffectiveShape(cu), mm(0.3)):
                    return False
    return True


degisen_ag = set()
yeni_ped_ag = set()   # yalniz yeni parca pedi eklenen aglar: yollari silinmez, baglanti el_yol ile
# --- eksik parcalar
for ref, (val, fps) in comps.items():
    if ref in fp:
        continue
    lib, name = fps.split(":")
    yol = (sys.argv[4] if len(sys.argv) > 4 else "minipa70.pretty") if lib == "minipa70" else f"{KLIB}/{lib}.pretty"
    f = pcbnew.FootprintLoad(yol, name)
    f.SetReference(ref)
    f.SetValue(val)
    b.Add(f)
    f.SetLayerAndFlip(pcbnew.B_Cu)
    hr, hp = HEDEF.get(ref, ("K5", "13"))
    tp = next(p for p in fp[hr].Pads() if p.GetNumber() == hp)
    tx, ty = T(tp.GetPosition().x), T(tp.GetPosition().y)
    yer = None
    for r in [x * 0.5 for x in range(4, 60)]:
        for k in range(int(2 * math.pi * r / 0.5) + 1):
            a = k * 0.5 / r
            for rot in (0, 90):
                f.SetOrientationDegrees(rot)
                f.SetPosition(V(tx + r * math.cos(a), ty + r * math.sin(a)))
                if bos_mu(f):
                    yer = (tx + r * math.cos(a), ty + r * math.sin(a), rot)
                    break
            if yer:
                break
        if yer:
            break
    if yer is None:
        f.SetPosition(V(tx, ty)); yer = (tx, ty, 0); print(ref, "bos yer yok: gecici hedefe kondu (sonra elle yerlestirilecek)")
    fp[ref] = f
    if "DNP" in val:
        f.SetDNP(True)
        f.SetExcludedFromBOM(True)
        f.SetExcludedFromPosFiles(True)
    print("eklendi", ref, val, "->", tuple(round(v, 2) for v in yer))

# --- aglar ve degerler
for ref, f in fp.items():
    if ref not in comps:
        continue
    if f.GetValue() != comps[ref][0]:
        f.SetValue(comps[ref][0])
    for p in f.Pads():
        k = (ref, p.GetNumber())
        if k not in pinnet:
            continue
        ad = pinnet[k]
        if ad.startswith("unconnected-"):
            continue
        if p.GetNetname() != ad:
            if p.GetNetname():                 # var olan ped ag degistirdi (yeni parcanin bos pedi sayilmaz)
                degisen_ag.update({p.GetNetname(), ad})
            else:
                yeni_ped_ag.add(ad)
            p.SetNet(netobj(ad))
            print("ag", ref, p.GetNumber(), "->", ad)

# --- agi degisen pedlere bagli eski yollar
sil = [t for t in b.GetTracks() if t.GetNetname() in degisen_ag and t.GetNetname() not in ("GND", "")]
for t in sil:
    b.Remove(t)
print("silinen yol", len(sil))
pcbnew.SaveBoard(sys.argv[1], b)
print("YENIDEN CIZILECEK:", ",".join(sorted(a for a in degisen_ag if a and a != "GND" and not a.startswith("unconnected"))))
print("BAGLANACAK (yeni ped):", ",".join(sorted(a for a in yeni_ped_ag - degisen_ag if a != "GND")))
print("kaydedildi")
