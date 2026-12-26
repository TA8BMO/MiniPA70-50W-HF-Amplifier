"""Cakisan serigrafi metinlerini (referans + footprint kullanici metni) parcanin cevresinde bos yere tasir.
Engel: ayni serigrafi katmanindaki tum sekiller/metinler (kendi parcasininki dahil), o yuzdeki bakir pedler
(+0.15 mm), kart kenari (0.5 mm). Yer yoksa 0.8 mm'ye kucultup tekrar dener; yine yoksa listeler."""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
MM = pcbnew.FromMM
eb = b.GetBoardEdgesBoundingBox(); KEN = MM(0.5)
X0, Y0, X1, Y1 = eb.GetLeft() + KEN, eb.GetTop() + KEN, eb.GetRight() - KEN, eb.GetBottom() - KEN
SILK = (pcbnew.F_SilkS, pcbnew.B_SilkS)

def silk_texts(fp):
    out = []
    r = fp.Reference()
    if r.IsVisible() and r.GetLayer() in SILK: out.append(r)
    for g in fp.GraphicalItems():
        if isinstance(g, pcbnew.PCB_TEXT) and g.GetLayer() in SILK and g.IsVisible(): out.append(g)
    return out

def engeller(layer):
    cu = pcbnew.F_Cu if layer == pcbnew.F_SilkS else pcbnew.B_Cu
    obs, pads = [], []
    for fp in b.Footprints():
        for g in fp.GraphicalItems():
            if g.GetLayer() == layer: obs.append(g)
        for f in (fp.Reference(), fp.Value()):
            if f.IsVisible() and f.GetLayer() == layer: obs.append(f)
        for p in fp.Pads():
            if p.IsOnLayer(cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: pads.append(p)
    for d in b.GetDrawings():
        if d.GetLayer() == layer: obs.append(d)
    return obs, pads, cu

CACHE = {}
def carpisma(t):
    layer = t.GetLayer()
    if layer not in CACHE: CACHE[layer] = engeller(layer)
    obs, pads, cu = CACHE[layer]
    bb = t.GetBoundingBox()
    if bb.GetLeft() < X0 or bb.GetTop() < Y0 or bb.GetRight() > X1 or bb.GetBottom() > Y1: return "kenar"
    sh = t.GetEffectiveShape(layer)
    for o in obs:
        if o is t or (o.m_Uuid.AsString() == t.m_Uuid.AsString()): continue
        if not o.GetBoundingBox().Intersects(bb): continue
        if o.GetEffectiveShape(layer).Collide(sh, MM(0.1)): return "silk"
    for p in pads:
        if not p.GetBoundingBox().Intersects(bb.Inflate(MM(0.2)) if False else bb): pass
        pl = cu if p.IsOnLayer(cu) else pcbnew.F_Cu
        if p.GetEffectiveShape(pl).Collide(sh, MM(0.15)): return "bakir"
    return None

def adaylar(fp, t):
    cb = fp.GetCourtyard(pcbnew.F_CrtYd if fp.GetLayer() == pcbnew.F_Cu else pcbnew.B_CrtYd).BBox()
    if cb.GetWidth() == 0: cb = fp.GetBoundingBox(False)
    cx, cy = cb.GetCenter().x, cb.GetCenter().y
    w2, h2 = cb.GetWidth() // 2, cb.GetHeight() // 2
    out = [(cx, cy)]
    for ek in (0.6, 1.0, 1.6, 2.4, 3.4, 4.6):
        e = MM(ek)
        for dx, dy in ((0, -(h2 + e)), (0, h2 + e), (-(w2 + e), 0), (w2 + e, 0),
                       (-(w2 + e), -(h2 + e)), (w2 + e, -(h2 + e)), (-(w2 + e), h2 + e), (w2 + e, h2 + e)):
            out.append((cx + dx, cy + dy))
    # yogun bolge: parca icinde kaydirmalar
    for fx in (-0.5, -0.25, 0.25, 0.5):
        for fy in (-0.5, -0.25, 0, 0.25, 0.5):
            out.append((cx + int(fx * 2 * w2), cy + int(fy * 2 * h2)))
    return out

tasindi, kalan = [], []
for fp in sorted(b.Footprints(), key=lambda f: f.GetReference()):
    for t in silk_texts(fp):
        neden = carpisma(t)
        if not neden: continue
        eski = (t.GetPosition(), t.GetTextAngleDegrees(), t.GetTextHeight(), t.GetTextWidth(), t.GetTextThickness())
        bulundu = False
        for boy in (None, 0.8, 0.6):
            if boy:
                t.SetTextHeight(MM(boy)); t.SetTextWidth(MM(boy)); t.SetTextThickness(MM(0.12 if boy >= 0.8 else 0.1))
            for aci in (0, 90):
                t.SetTextAngleDegrees(aci)
                for x, y in adaylar(fp, t):
                    t.SetPosition(pcbnew.VECTOR2I(int(x), int(y)))
                    if carpisma(t) is None:
                        bulundu = True; break
                if bulundu: break
            if bulundu: break
        ad = f"{fp.GetReference()}:{t.GetText() if not isinstance(t, pcbnew.PCB_FIELD) else 'ref'}"
        if bulundu:
            tasindi.append((ad, neden, round(pcbnew.ToMM(t.GetTextHeight()), 2)))
        else:
            t.SetPosition(eski[0]); t.SetTextAngleDegrees(eski[1]); t.SetTextHeight(eski[2]); t.SetTextWidth(eski[3]); t.SetTextThickness(eski[4])
            kalan.append((ad, neden))
print("tasindi", len(tasindi)); [print("  ", *x) for x in tasindi]
print("yer bulunamadi", len(kalan)); [print("  ", *x) for x in kalan]
pcbnew.SaveBoard(sys.argv[1], b)
