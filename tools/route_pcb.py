"""MiniPA70 Rev2: iki asamali yol cizimi (Freerouting JAR) + GND dokumu + onarimlar.

Kullanim (KiCad'in Python'u; kartin yaninda ayni adli .kicad_pro bulunmali, net siniflari
net_siniflari.py ile once yazilir):
  python.exe route_pcb.py <faz> <kart.kicad_pcb> <calisma_dizini> [drc.json]

Fazlar (sirayla):
  dsn_kritik : yollari/dokumleri siler; yalniz kritik siniflardaki (RF_GUC, GUC, VBAT, RF_GIRIS) aglari
               DSN'e koyar. -> kart.dsn
  ses_kilit  : kart.ses'i alir, bosta vialari siler, TUM yollari kilitler, kaydeder.
  dsn_kalan  : kilitli kritik yollar sabit kalir; GND disindaki kalan aglar DSN'e. -> kart.dsn
  ses        : kart.ses'i alir, bosta vialari siler, kaydeder.
  dokum      : iki yuzde GND dokumu (SMD dolu baglanti, THT isil rolyef), pedlerden uzak 5 mm
               izgarada dikis viasi, doldurur, kaydeder.
  gnd_onar   : drc.json'daki bagsiz GND pedlerine kisa yol + via ekler, doldurur, kaydeder.
Freerouting fazlar arasinda ayri calistirilir:
  java -jar freerouting.jar -de kart.dsn -do kart.ses -mp N --gui.enabled=false
Bu bir TASLAK aracidir: RF yollari elle gozden gecirilmeli.
"""
import json
import math
import re
import sys
from pathlib import Path

import pcbnew

PHASE, PCB, WORK = sys.argv[1], sys.argv[2], Path(sys.argv[3])
WORK.mkdir(parents=True, exist_ok=True)
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
DSN, SES = WORK / "kart.dsn", WORK / "kart.ses"
# BESLEME (BIAS_TOP, +8V_BIAS, +5V_AON...) da kritik asamada: taslak 5'te kalan asamaya birakilinca sinyaller
# yeri kapatti, sik SMD kumelerindeki besleme pedlerine (U8.10, R27, C2, R7) giris kalmadi.
KRITIK = {"DRAIN", "RF_GUC", "GUC", "VBAT", "RF_GIRIS", "BESLEME"}
EDGE_SHRINK_UM = 350          # Freerouting kart kenarindan Default aralik (0,2) birakir; 0,5 kurali icin ice cek

board = pcbnew.LoadBoard(PCB)
try:
    board.SynchronizeNetsAndNetClasses(True)
except Exception as e:  # API farki
    print("netclass senkron uyarisi:", e)
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = mm(0.15)  # Freerouting SMD pede girerken 0,15 mm'ye inceltiyor (uretici siniri ~0,13)
gnd = board.FindNet("GND") or board.FindNet("/GND")


def netclass_of(net):
    for f in ("GetNetClassName",):
        try:
            return getattr(net, f)()
        except Exception:
            pass
    return net.GetNetClass().GetName()


def strip_nets(txt, keep):
    """network bolumunden 'keep' disindaki aglari ve sinif listelerindeki adlarini cikarir."""
    removed = set()

    def net_sub(m):
        name = m.group(1).strip('"')
        if keep(name):
            return m.group(0)
        removed.add(name)
        return ""
    txt = re.sub(r"\(net\s+(\"[^\"]+\"|[^\s()]+)\s*\(pins[^)]*\)\s*\)", net_sub, txt)

    def class_sub(m):
        head, names, tail = m.group(1), m.group(2), m.group(3)
        toks = [t for t in names.split() if t.strip('"') not in removed]
        return head + " ".join(toks) + tail
    txt = re.sub(r"(\(class\s+\S+\s+)([^()]*?)(\s*\()", class_sub, txt)
    return txt, removed


def shrink_boundary(txt):
    def sub(m):
        nums = [float(v) for v in m.group(2).split()]
        xs, ys = nums[0::2], nums[1::2]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        out = []
        for x, y in zip(xs, ys):
            out += [x + (EDGE_SHRINK_UM if x < cx else -EDGE_SHRINK_UM),
                    y + (EDGE_SHRINK_UM if y < cy else -EDGE_SHRINK_UM)]
        return m.group(1) + " ".join(f"{v:g}" for v in out) + m.group(3)
    return re.sub(r"(\(boundary\s*\(path pcb \S+\s+)([-\d.\s]+?)(\)\s*\))", sub, txt, count=1)


def wire_keepouts(txt, layers):
    """Verilen katmanlara kart boyu 'wire_keepout' ekler (yol yasak, via serbest)."""
    bb = board.GetBoardEdgesBoundingBox()
    x1, y1 = pcbnew.ToMM(bb.GetX()) * 1000, -pcbnew.ToMM(bb.GetBottom()) * 1000
    x2, y2 = pcbnew.ToMM(bb.GetRight()) * 1000, -pcbnew.ToMM(bb.GetY()) * 1000
    ko = "".join(f"    (wire_keepout (rect {ly} {x1:g} {y1:g} {x2:g} {y2:g}))\n" for ly in layers)
    i = txt.find("    (via ")
    if i < 0:
        raise SystemExit("DSN'de (via ...) yapisi bulunamadi; keepout eklenemedi")
    return txt[:i] + ko + txt[i:]


def lpf_keepout(txt):
    """LPF bolgesine tum katmanlarda yol + via yasagi (HATA_DEFTERI D17). LPF'in kendi aglari zaten cizili
    ve kilitli (fix); yasak yalniz yeni yollari etkiler. Yasak kartta kalmaz, yalniz DSN'de."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from lpf_analiz import lpf_rect
    r = lpf_rect(board)
    x1, y1, x2, y2 = r[0] * 1000, -r[3] * 1000, r[2] * 1000, -r[1] * 1000
    ko = "".join(f"    (keepout \"\" (rect {ly} {x1:g} {y1:g} {x2:g} {y2:g}))\n"
                 for ly in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"))
    i = txt.find("    (via ")
    if i < 0:
        raise SystemExit("DSN'de (via ...) yapisi bulunamadi; LPF yasagi eklenemedi")
    print(f"LPF yasagi: x {r[0]:.1f}..{r[2]:.1f}, y {r[1]:.1f}..{r[3]:.1f} (tum katmanlar)")
    return txt[:i] + ko + txt[i:]


def export_dsn(keep, ic_yasak=(), lpf_yasak=False):
    if not pcbnew.ExportSpecctraDSN(board, str(DSN)):
        raise SystemExit("DSN disa aktarma basarisiz")
    txt = DSN.read_text(encoding="utf-8")
    txt, removed = strip_nets(txt, keep)
    txt = re.sub(r"\(outline \((?:path|polygon|rect|circle) [^()]*\)\)", "", txt)   # yalniz gorsel
    txt = shrink_boundary(txt)
    if lpf_yasak:
        txt = lpf_keepout(txt)
    if board.GetCopperLayerCount() >= 4:
        # In1 = kesintisiz GND duzlemi. "type power" isareti yetmedi (Freerouting yol koydu), kart boyu
        # wire_keepout ise vialari da engelledi (0 via, 167 bagsiz). Dogru yol: Freerouting kural dosyasi,
        # layer_rule (active off): o katmana yol yok, vialar gecer. Freerouting'e -dr kart.rules verilir.
        name = DSN.stem          # Freerouting kural dosyasinda dosya adini ('kart') bekliyor
        kapali = {"In1.Cu"} | set(ic_yasak)
        rules = "(rules PCB " + name + "\n  (autoroute_settings\n"
        # Katman maliyeti: kritik asamada alt yuz pahali (3/4) -> guc/RF ust yuzu tercih eder, alt yuz
        # (SMD'lerin oldugu yuz) kontrol sinyallerine kalir. (Taslak 3'te kritik yollarin 716 parcasi alttaydi.)
        cost = {"F.Cu": (1.0, 2.0), "In1.Cu": (1.0, 2.0), "In2.Cu": (1.0, 2.0),
                "B.Cu": (3.0, 4.0) if ic_yasak else (1.0, 2.0)}
        yon = {"F.Cu": "horizontal", "In1.Cu": "vertical", "In2.Cu": "vertical", "B.Cu": "vertical"}
        for ly in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"):
            rules += (f"    (layer_rule {ly}\n      (active {'off' if ly in kapali else 'on'})\n"
                      f"      (preferred_direction {yon[ly]})\n"
                      f"      (preferred_direction_trace_costs {cost[ly][0]})\n"
                      f"      (against_preferred_direction_trace_costs {cost[ly][1]})\n    )\n")
        rules += "  )\n)\n"
        (WORK / "kart.rules").write_text(rules, encoding="utf-8")
        print("yol kapali katmanlar (kart.rules):", sorted(kapali))
    DSN.write_text(txt, encoding="utf-8")
    nets = re.findall(r"\(net\s+(\"[^\"]+\"|[^\s()]+)\s*\(pins", txt)
    print(f"DSN: {len(nets)} ag yonlendirilecek, {len(removed)} ag cikarildi; kilitli yol: "
          f"{txt.count('(type protect)') + txt.count('(type fix)')}")   # KiCad kilitli yolu 'fix' yazar


def remove_dangling_vias():
    """Bir katmandan fazlasinda yol baglantisi olmayan (GND disi) vialari siler."""
    ends = {}
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T:
            for p in (t.GetStart(), t.GetEnd()):
                ends.setdefault((p.x, p.y, t.GetNetCode()), set()).add(t.GetLayer())
    pads = {}
    for p in board.GetPads():
        pos = p.GetPosition()
        pads[(pos.x, pos.y, p.GetNetCode())] = True
    dead = []
    for v in [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]:
        if v.GetNetCode() == gnd.GetNetCode():
            continue
        pos = v.GetPosition()
        layers = ends.get((pos.x, pos.y, v.GetNetCode()), set())
        if len(layers) < 2 and (pos.x, pos.y, v.GetNetCode()) not in pads:
            dead.append(v)
    for v in dead:        # silme en sonda: sonrasinda GetTracks() SWIG'de bozuluyor
        board.Remove(v)
    print("silinen bosta via:", len(dead))
    return len(dead)


def import_ses(lock):
    if not pcbnew.ImportSpecctraSES(board, str(SES)):
        raise SystemExit("SES ice aktarma basarisiz")
    tracks = list(board.GetTracks())
    if lock:
        for t in tracks:
            t.SetLocked(True)
    trk = sum(1 for t in tracks if t.Type() == pcbnew.PCB_TRACE_T)
    via = sum(1 for t in tracks if t.Type() == pcbnew.PCB_VIA_T)
    n = remove_dangling_vias()
    print(f"yol parcasi {trk}, via {via - n}, kilit={lock}")


def zones_gnd():
    return [z for z in board.Zones() if z.GetNetCode() == gnd.GetNetCode()]


def inside(z, x, y):
    return z.GetFilledPolysList(z.GetLayer()).Contains(V(x, y))


def pad_list():
    out = []
    for p in board.GetPads():
        pos = p.GetPosition()
        sz = p.GetSize()
        r = max(pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)) / 2
        if p.GetDrillSize().x > 0:
            r = max(r, pcbnew.ToMM(p.GetDrillSize().x) / 2)
        out.append((pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y), r, p))
    return out


RING = [(0, 0), (1.0, 0), (-1.0, 0), (0, 1.0), (0, -1.0), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7)]


def via_ok(x, y, pads, zones, skip_pad=None):
    if any(math.hypot(px - x, py - y) < r + 0.9 for px, py, r, p in pads if p is not skip_pad):
        return False
    return all(inside(z, x + dx, y + dy) for z in zones for dx, dy in RING)


def add_via(x, y):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(V(x, y))
    v.SetWidth(mm(0.8))
    v.SetDrill(mm(0.4))
    v.SetNetCode(gnd.GetNetCode())
    board.Add(v)


filler = pcbnew.ZONE_FILLER(board)

def pad_xy(ref, num):
    p = board.FindFootprintByReference(ref).FindPadByNumber(num)
    return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), p.GetNetCode()


def draw(points, layer, width, netcode):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(x0, y0))
        t.SetEnd(V(x1, y1))
        t.SetWidth(mm(width))
        t.SetLayer(layer)
        t.SetNetCode(netcode)
        t.SetLocked(True)
        board.Add(t)


if PHASE == "katman4":
    # 4 katman: F.Cu (parca, RF) / In1.Cu (GND duzlemi) / In2.Cu (besleme + sinyal) / B.Cu (SMD, sinyal)
    board.SetCopperLayerCount(4)
    print("bakir katman sayisi:", board.GetCopperLayerCount())
    pcbnew.SaveBoard(PCB, board)
    raise SystemExit(0)

if PHASE == "on_yol":
    # 6,4 A'lik kisa yollar elle (3 mm, kilitli). F1 270 derecede: F1.1 (VIN_RAW) ustte, F1.2 (VBAT) altta.
    # VIN_RAW: J3 pad 1 -> F1 pad 1, dik inip 45 derece                       [ust yuz]
    # VBAT   : F1 pad 2 -> R45 pad 1 (sont VBAT ucu, R45 dik x 172'de)        [alt yuz]
    jx, jy, jn = pad_xy("J3", "1")
    fax, fay, _ = pad_xy("F1", "1")
    fbx, fby, fbn = pad_xy("F1", "2")
    rx, ry, _ = pad_xy("R45", "1")
    draw([(jx, jy), (jx, fay - (fax - jx)), (fax, fay)], pcbnew.F_Cu, 3.0, jn)
    # yol pedin sag yarisinda biter: pedin solundaki ISNS_P Kelvin pedine >= 0,4 mm aralik
    draw([(fbx, fby), (rx + 2.0, ry), (rx + 1.0, ry)], pcbnew.B_Cu, 3.0, fbn)
    print(f"on yol: VIN_RAW J3({jx:.1f},{jy:.1f})->F1({fax:.1f},{fay:.1f}); VBAT F1({fbx:.1f},{fby:.1f})->R45({rx:.1f},{ry:.1f})")
    pcbnew.SaveBoard(PCB, board)
    raise SystemExit(0)

if PHASE == "dsn_kritik":
    for t in [t for t in board.GetTracks() if not t.IsLocked()]:   # on_yol'un kilitli yollari kalir
        board.Remove(t)
    for z in list(board.Zones()):
        board.Remove(z)
    names = {n.GetNetname(): netclass_of(n) for n in board.GetNetsByName().values()}
    # kritik guc/RF yollari yalniz dis katmanlarda (ic katman bakiri ince [V], In2 = sinyal)
    export_dsn(lambda name: names.get(name, names.get("/" + name, "")) in KRITIK, ic_yasak=("In2.Cu",))
    pcbnew.SaveBoard(PCB, board)
elif PHASE == "ses_kilit":
    import_ses(lock=True)
    pcbnew.SaveBoard(PCB, board)
elif PHASE == "dsn_kalan":
    export_dsn(lambda name: name.lstrip("/") != "GND")
elif PHASE == "yasak_temizle":
    # Taslak 6'dan LPF yasakli yeniden cizim (HATA_DEFTERI D17): dokumler, GND yollari/vialari, tum Default
    # sinif yollar ve LPF'ten gecen BESLEME aglarinin yollari silinir. Kilitli guc/RF ve diger BESLEME kalir.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from lpf_analiz import lpf_rect, yerli_aglar, icinde
    r = lpf_rect(board)
    yerli = yerli_aglar(board, r)
    T_ = pcbnew.ToMM
    yabanci_besleme = set()
    for t in board.GetTracks():
        n = t.GetNetname()
        if n in yerli or t.GetNetCode() == 0 or netclass_of(t.GetNet()) != "BESLEME":
            continue
        pts = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
        if any(icinde(r, T_(p.x), T_(p.y)) for p in pts):
            yabanci_besleme.add(n)
    sil = [t for t in board.GetTracks()
           if t.GetNetCode() > 0 and (t.GetNetCode() == gnd.GetNetCode()
                                      or netclass_of(t.GetNet()) == "Default"
                                      or t.GetNetname() in yabanci_besleme)]
    zs = list(board.Zones())
    for t in sil:
        board.Remove(t)
    for z in zs:
        board.Remove(z)
    print(f"silinen: {len(sil)} yol/via, {len(zs)} dokum; yeniden cizilecek BESLEME: {sorted(yabanci_besleme)}")
    pcbnew.SaveBoard(PCB, board)
elif PHASE == "dsn_kalan_yasak":
    export_dsn(lambda name: name.lstrip("/") != "GND", lpf_yasak=True)
elif PHASE == "ses":
    import_ses(lock=False)
    pcbnew.SaveBoard(PCB, board)
elif PHASE == "dokum":
    for z in list(board.Zones()):
        board.Remove(z)
    bb = board.GetBoardEdgesBoundingBox()
    W, H = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
    conn = getattr(pcbnew, "ZONE_CONNECTION_THT_THERMAL", pcbnew.ZONE_CONNECTION_THERMAL)
    cu_layers = [pcbnew.F_Cu, pcbnew.B_Cu]
    if board.GetCopperLayerCount() >= 4:
        cu_layers += [pcbnew.In1_Cu, pcbnew.In2_Cu]
    for layer in cu_layers:
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNetCode(gnd.GetNetCode())
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((0.6, 0.6), (W - 0.6, 0.6), (W - 0.6, H - 0.6), (0.6, H - 0.6)):
            ol.Append(mm(x), mm(y))
        z.SetMinThickness(mm(0.3))
        z.SetThermalReliefGap(mm(0.5))
        z.SetThermalReliefSpokeWidth(mm(0.6))
        z.SetPadConnection(conn)
        try:
            z.SetLocalClearance(mm(0.4))
        except Exception:
            pass
        try:
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        except Exception:
            pass
        board.Add(z)
    filler.Fill(board.Zones())
    # dikis viasi TUM katmanlarin GND dokumu icinde olmali. (Onceki surum In2'yi atliyordu; vialar
    # In2'deki sinyal yollarinin ustune dustu -> kisa devre. HATA_DEFTERI D9.)
    zs = zones_gnd()
    pads, n = pad_list(), 0
    y = 2.5
    while y < H - 2:
        x = 2.5
        while x < W - 2:
            if via_ok(x, y, pads, zs):
                add_via(x, y)
                n += 1
            x += 5.0
        y += 5.0
    filler.Fill(board.Zones())
    print("dikis viasi:", n)
    pcbnew.SaveBoard(PCB, board)
elif PHASE == "gnd_onar":
    drc = json.load(open(sys.argv[4], encoding="utf-8"))
    pads, zs = pad_list(), zones_gnd()
    targets = {}
    for u in drc.get("unconnected_items", []):
        for it in u["items"]:
            d = it["description"]
            if "[GND]" in d and "Bölge" not in d and "Zone" not in d:
                targets[(round(it["pos"]["x"], 3), round(it["pos"]["y"], 3))] = d
    fixed, failed = 0, []
    for (tx, ty), d in targets.items():
        cand = [(px, py, r, p) for px, py, r, p in pads
                if math.hypot(px - tx, py - ty) < 0.05 and p.GetNetCode() == gnd.GetNetCode()]
        if not cand:
            failed.append(d)
            continue
        px, py, r, pad = cand[0]
        layer = pcbnew.B_Cu if pad.IsOnLayer(pcbnew.B_Cu) and not pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.F_Cu
        zl = [z for z in zs if z.GetLayer() == layer]
        # via tum katmanlari deler: TUM katmanlarin GND dokumunde (baska bakir yokken) yer bulmali
        zvia = zs
        done = False
        for dist in (1.6, 2.0, 2.5, 3.0, 3.5):
            for ang in range(0, 360, 30):
                vx = px + dist * math.cos(math.radians(ang))
                vy = py + dist * math.sin(math.radians(ang))
                if not via_ok(vx, vy, pads, zvia, skip_pad=pad):
                    continue
                # pedden viaya giden yol (pedin katmaninda) dokum icinden gecmeli
                steps = max(2, int((dist - r - 0.6) / 0.25))
                path_ok = all(inside(zl[0], px + (r + 0.6 + k * (dist - r - 0.6) / steps) * math.cos(math.radians(ang)),
                                     py + (r + 0.6 + k * (dist - r - 0.6) / steps) * math.sin(math.radians(ang)))
                              for k in range(steps + 1)) if zl else False
                if not path_ok:
                    continue
                add_via(vx, vy)
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(V(px, py))
                t.SetEnd(V(vx, vy))
                t.SetWidth(mm(0.4))
                t.SetLayer(layer)
                t.SetNetCode(gnd.GetNetCode())
                board.Add(t)
                done = True
                break
            if done:
                break
        if done:
            fixed += 1
        else:
            failed.append(d)
    filler.Fill(board.Zones())
    print(f"GND onarim: {fixed} ped baglandi, {len(failed)} kaldi")
    for d in failed[:15]:
        print("  kalan:", d)
    pcbnew.SaveBoard(PCB, board)
elif PHASE == "dokum_ayar":
    # 2,54 mm aralikli pin siralarindaki GND pedleri (Nano, TO-220 orta bacak, trimmer) 0,4 mm dokum
    # araligiyla isil kol alamiyordu. Aralik 0,25 mm, kol 0,5 mm; In1 duzleminde THT pedleri dolu baglanti.
    for z in zones_gnd():
        try:
            z.SetLocalClearance(mm(0.25))
        except Exception:
            pass
        z.SetThermalReliefSpokeWidth(mm(0.5))
        if z.GetLayer() == getattr(pcbnew, "In1_Cu", -1):
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    filler.Fill(board.Zones())
    print("dokum ayari: aralik 0,25 mm, kol 0,5 mm, In1 dolu baglanti")
    pcbnew.SaveBoard(PCB, board)
elif PHASE == "besleme5v":
    # In2'de kontrol seridine +5V_AON bakir alani (42 pedin 36'si x 7-115, y 85-106'da). Oncelik GND'den yuksek.
    n5 = board.FindNet("+5V_AON") or board.FindNet("/+5V_AON")
    z = pcbnew.ZONE(board)
    z.SetLayer(pcbnew.In2_Cu)
    z.SetNetCode(n5.GetNetCode())
    ol = z.Outline()
    ol.NewOutline()
    yb = pcbnew.ToMM(board.GetBoardEdgesBoundingBox().GetBottom()) - 0.6   # kart boyu degisebilir (v6: 114 mm)
    for x, y in ((2.0, 84.0), (122.0, 84.0), (122.0, yb), (2.0, yb)):
        ol.Append(mm(x), mm(y))
    z.SetMinThickness(mm(0.3))
    z.SetPadConnection(getattr(pcbnew, "ZONE_CONNECTION_THT_THERMAL", pcbnew.ZONE_CONNECTION_THERMAL))
    z.SetThermalReliefGap(mm(0.5))
    z.SetThermalReliefSpokeWidth(mm(0.6))
    z.SetAssignedPriority(1)
    try:
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    except Exception:
        pass
    board.Add(z)
    filler.Fill(board.Zones())
    print("+5V In2 alani eklendi")
    pcbnew.SaveBoard(PCB, board)
elif PHASE in ("onar", "ada_dikis"):
    cu = [pcbnew.F_Cu, pcbnew.B_Cu] + ([pcbnew.In1_Cu, pcbnew.In2_Cu] if board.GetCopperLayerCount() >= 4 else [])
    by_layer = {L: [z for z in board.Zones() if z.GetLayer() == L] for L in cu}
    pads = pad_list()

    def free_all(x, y, skip_pad=None, ring=1.0, pad_m=0.9):
        """Via her katmani deler: her katmanda bir dokumun (hangi agin olursa olsun) icinde ve pedlerden uzak."""
        if any(math.hypot(px - x, py - y) < r + pad_m for px, py, r, p in pads if p is not skip_pad):
            return False
        rg = [(dx * ring, dy * ring) for dx, dy in RING]
        return all(any(all(inside(z, x + dx, y + dy) for dx, dy in rg) for z in by_layer[L]) for L in cu)

    def add_via_net(x, y, netcode, w=0.8, d=0.4):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(V(x, y))
        v.SetWidth(mm(w))
        v.SetDrill(mm(d))
        v.SetNetCode(netcode)
        board.Add(v)

    if PHASE == "onar":
        netname, drc = sys.argv[4], json.load(open(sys.argv[5], encoding="utf-8"))
        net = board.FindNet(netname) or board.FindNet("/" + netname)
        targets = {}
        for u in drc.get("unconnected_items", []):
            for it in u["items"]:
                d = it["description"]
                if f"[{netname}]" in d and "Bölge" not in d and "Zone" not in d and "Yol" not in d:
                    targets[(round(it["pos"]["x"], 3), round(it["pos"]["y"], 3))] = d
        fixed, failed = 0, []
        for (tx, ty), d in targets.items():
            cand = [(px, py, r, p) for px, py, r, p in pads
                    if math.hypot(px - tx, py - ty) < 0.05 and p.GetNetCode() == net.GetNetCode()]
            if not cand or cand[0][3].GetDrillSize().x > 0:   # THT ped her katmanda: via cozmez
                failed.append(d)
                continue
            px, py, r, pad = cand[0]
            layer = pcbnew.B_Cu if pad.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
            done = False
            for dist in (1.4, 1.8, 2.2, 2.8, 3.5, 4.5):
                for ang in range(0, 360, 20):
                    vx = px + dist * math.cos(math.radians(ang))
                    vy = py + dist * math.sin(math.radians(ang))
                    if not free_all(vx, vy, skip_pad=pad):
                        continue
                    # via hedef agin bir bakir alaninin icinde olmali (yoksa bosta kalir; HATA_DEFTERI D11)
                    if not any(inside(z, vx, vy) for z in board.Zones() if z.GetNetCode() == net.GetNetCode()):
                        continue
                    steps = max(2, int((dist - r - 0.5) / 0.2))
                    ok = all(any(inside(z, px + (r + 0.5 + k * (dist - r - 0.5) / steps) * math.cos(math.radians(ang)),
                                        py + (r + 0.5 + k * (dist - r - 0.5) / steps) * math.sin(math.radians(ang)))
                                 for z in by_layer[layer]) for k in range(steps + 1))
                    if not ok:
                        continue
                    add_via_net(vx, vy, net.GetNetCode())
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(V(px, py))
                    t.SetEnd(V(vx, vy))
                    t.SetWidth(mm(0.4))
                    t.SetLayer(layer)
                    t.SetNetCode(net.GetNetCode())
                    board.Add(t)
                    done = True
                    break
                if done:
                    break
            if done:
                fixed += 1
            else:
                failed.append(d)
        filler.Fill(board.Zones())
        print(f"{netname} onarim: {fixed} ped baglandi, {len(failed)} kaldi")
        for d in failed[:12]:
            print("  kalan:", d)
    else:
        # her GND dokum adacigina (In1 disi) en az bir via: adacik In1 duzlemine baglanir
        # yalniz vialar sayilir: adacik icindeki THT GND pedi isil kollari kurulamadiysa (starved_thermal)
        # adacigi baglamaz (taslak 5: 14 starved_thermal, 25 adacik)
        have = [(pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)) for t in board.GetTracks()
                if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == gnd.GetNetCode()]
        added = 0
        for z in zones_gnd():
            if z.GetLayer() == getattr(pcbnew, "In1_Cu", -1):
                continue
            ps = z.GetFilledPolysList(z.GetLayer())
            for i in range(ps.OutlineCount()):
                ch = ps.Outline(i)
                if any(ch.PointInside(V(hx, hy)) for hx, hy in have):
                    continue
                bb = ch.BBox()
                x0, y0 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
                x1, y1 = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
                found = None
                # once 0,8/0,4 via (halka 1,0 mm), sigmazsa 0,6/0,3 via (halka 0,6 mm)
                for vw, vd, ring, pm, step in ((0.8, 0.4, 1.0, 0.9, 0.75), (0.6, 0.3, 0.6, 0.65, 0.3)):
                    y = y0 + 0.3
                    while found is None and y < y1:
                        x = x0 + 0.3
                        while x < x1:
                            if ch.PointInside(V(x, y)) and free_all(x, y, ring=ring, pad_m=pm):
                                found = (x, y, vw, vd)
                                break
                            x += step
                        y += step
                    if found:
                        break
                if found:
                    add_via_net(found[0], found[1], gnd.GetNetCode(), found[2], found[3])
                    have.append(found[:2])
                    added += 1
        filler.Fill(board.Zones())
        print("adacik viasi:", added)
    pcbnew.SaveBoard(PCB, board)
else:
    raise SystemExit("bilinmeyen faz")
