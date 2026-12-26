"""MiniPA70 Rev2: tek tek ag icin izgara tabanli labirent yonlendirici (A*).

Freerouting'in birakamadigi baglantilari (ozellikle VDRAIN ve T2_CT gibi genis guc yollari) cizer.
Kullanim (KiCad'in Python'u):
  python.exe el_yol.py <kart.kicad_pcb> <AG1,AG2,...> [katmanlar: F,In2,B]

Yontem:
- Kart 0,2 mm izgaraya bolunur. Her katmanda baska aglarin bakiri (ped, yol, via, ayak izi bakir sekli)
  ve kart kenari "yol yari genisligi + aralik + 0,05 mm pay" kadar sisirilip engel isaretlenir.
  Dokum bolgeleri engel sayilmaz; en sonda yeniden doldurulur (yollara yer acarlar).
- Agin ogeleri (ped, yol, via, ayni agin dokumu) birlesik gruplara ayrilir. Ilk gruptan digerlerine en kisa
  yol A* ile bulunur. Yolun uclari ped/yol bakirinin ICINDE ve aralik kuralina uyan hucrelerdir.
- Guc aglari (GUC/DRAIN) ic katmana inmez, via cok pahalidir; sigmazsa genislik kademeli dusurulur ve raporlanir.
- Yollar kilitlenir. Dogrulama: KiCad DRC.
"""
import heapq
import math
import sys

import pcbnew

PCB = sys.argv[1]
SOK = len(sys.argv) > 4 and sys.argv[4] in ("sok", "sok2", "yeniden")   # sokerek yonlendirme (kilitsiz Default)
YENIDEN = len(sys.argv) > 4 and sys.argv[4] == "yeniden"   # agin Default yollarini silip sokerek bastan ciz
SOK2 = len(sys.argv) > 4 and sys.argv[4] == "sok2"             # + kilitli BESLEME yollari da sokulebilir
NETS, W_OVR = [], {}          # "AG" ya da "AG:genislik_mm"
for _n in sys.argv[2].split(","):
    if _n:
        _a, _, _w = _n.partition(":")
        NETS.append(_a)
        if _w:
            W_OVR[_a] = float(_w)
LAYER_ARG = sys.argv[3].split(",") if len(sys.argv) > 3 else ["F", "In2", "B"]
RES = 0.2
PAY = 0.05
mm = pcbnew.FromMM
T = pcbnew.ToMM
board = pcbnew.LoadBoard(PCB)

LMAP = {"F": pcbnew.F_Cu, "In2": pcbnew.In2_Cu, "B": pcbnew.B_Cu}
ALL_CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
# sinif -> (genislik, aralik) mm; net_siniflari.py ile ayni
CLS = {"DRAIN": (2.5, 0.5), "RF_GUC": (1.0, 0.5), "GUC": (2.5, 0.4), "VBAT": (0.8, 0.3),
       "RF_GIRIS": (0.8, 0.3), "BESLEME": (0.6, 0.25), "Default": (0.3, 0.2)}
POWER = {"DRAIN", "GUC"}

# LPF yasak bolgesi (HATA_DEFTERI D17): bolgede pedi olmayan ("yabanci") aglar LPF toroid/kondansator alanina
# hicbir katmanda giremez (yol da via da). Kapatmak icin EL_YOL_YASAK=0.
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lpf_analiz import lpf_rect, yerli_aglar  # noqa: E402
YASAK = os.environ.get("EL_YOL_YASAK", "1") != "0"
LPF_R = lpf_rect(board) if YASAK else None
LPF_YERLI = yerli_aglar(board, LPF_R) if YASAK else set()

bb = board.GetBoardEdgesBoundingBox()
X0, Y0 = T(bb.GetX()), T(bb.GetY())
W, H = T(bb.GetWidth()), T(bb.GetHeight())
NX, NY = int(W / RES) + 1, int(H / RES) + 1
_cls_cache = {}


def cls_of(netname):
    if netname in _cls_cache:
        return _cls_cache[netname]
    c = "Default"
    n = board.FindNet(netname)
    if n is not None and n.GetNetCode() > 0:
        try:
            c = n.GetNetClassName()
        except Exception:
            try:
                c = n.GetNetClass().GetName()
            except Exception:
                c = "Default"
        c = c.split(",")[0]
        if c not in CLS:
            c = "Default"
    _cls_cache[netname] = c
    return c


def via_w_of(v):
    try:
        return T(v.GetWidth(pcbnew.F_Cu))
    except Exception:
        return T(v.GetWidth())


def cell(x, y):
    return int(round((x - X0) / RES)), int(round((y - Y0) / RES))


def xy(i, j):
    return X0 + i * RES, Y0 + j * RES


def seg_dist(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L2))
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


def mark_rect(g, x0, y0, x1, y1):
    i0, j0 = cell(x0, y0)
    i1, j1 = cell(x1, y1)
    i0, j0, i1, j1 = max(0, i0), max(0, j0), min(NX - 1, i1), min(NY - 1, j1)
    if i1 < i0:
        return
    ones = b"\x01" * (i1 - i0 + 1)
    for j in range(j0, j1 + 1):
        g[j * NX + i0: j * NX + i1 + 1] = ones


def mark_seg(g, x0, y0, x1, y1, rad):
    i0, j0 = cell(min(x0, x1) - rad, min(y0, y1) - rad)
    i1, j1 = cell(max(x0, x1) + rad, max(y0, y1) + rad)
    for j in range(max(0, j0), min(NY - 1, j1) + 1):
        for i in range(max(0, i0), min(NX - 1, i1) + 1):
            px, py = xy(i, j)
            if seg_dist(px, py, x0, y0, x1, y1) <= rad:
                g[j * NX + i] = 1


def build_grids(target, hw, clr_own, layers, soft=False, yasak=False):
    """Her katman icin engel izgarasi (bytearray, 1 = dolu).
    soft=True: kilitsiz Default sinif yollar/vialar 'yumusak' engel olur (sokulebilir); (grids, sgrids, sitems) doner.
    yasak=True: LPF bolgesi (yol yari genisligi + pay sisirilmis) tum katmanlarda engel."""
    grids = {L: bytearray(NX * NY) for L in layers}
    sgrids = {L: bytearray(NX * NY) for L in layers} if soft else None
    sitems = []
    edge = 0.5 + hw + PAY
    for L in layers:
        g = grids[L]
        if yasak and LPF_R is not None:
            r_ = hw + PAY
            mark_rect(g, LPF_R[0] - r_, LPF_R[1] - r_, LPF_R[2] + r_, LPF_R[3] + r_)
        mark_rect(g, X0 - 1, Y0 - 1, X0 + W + 1, Y0 + edge)
        mark_rect(g, X0 - 1, Y0 + H - edge, X0 + W + 1, Y0 + H + 1)
        mark_rect(g, X0 - 1, Y0 - 1, X0 + edge, Y0 + H + 1)
        mark_rect(g, X0 + W - edge, Y0 - 1, X0 + W + 1, Y0 + H + 1)
    for p in board.GetPads():
        if p.GetNetCode() == target and target > 0:
            continue
        oc = CLS[cls_of(p.GetNetname())][1] if p.GetNetCode() > 0 else 0.25
        r = hw + max(clr_own, oc) + PAY
        b = p.GetBoundingBox()
        x0, y0, x1, y1 = T(b.GetX()), T(b.GetY()), T(b.GetRight()), T(b.GetBottom())
        tht = p.GetDrillSize().x > 0
        for L in layers:
            if tht or p.IsOnLayer(L):
                mark_rect(grids[L], x0 - r, y0 - r, x1 + r, y1 + r)
    for fp in board.GetFootprints():
        for it in fp.GraphicalItems():
            L = it.GetLayer()
            if L in grids:
                b = it.GetBoundingBox()
                r = hw + clr_own + PAY
                mark_rect(grids[L], T(b.GetX()) - r, T(b.GetY()) - r, T(b.GetRight()) + r, T(b.GetBottom()) + r)
    for t in board.GetTracks():
        if t.GetNetCode() == target:
            continue
        c_ = cls_of(t.GetNetname())
        oc = CLS[c_][1]
        yum = soft and t.GetNetCode() > 0 and t.GetNetname() != "GND" and (
            (not t.IsLocked() and c_ == "Default") or (SOK2 and c_ == "BESLEME"))
        gs = sgrids if yum else grids
        if t.Type() == pcbnew.PCB_VIA_T:
            rad = via_w_of(t) / 2 + hw + max(clr_own, oc) + PAY
            x, y = T(t.GetPosition().x), T(t.GetPosition().y)
            for L in layers:
                mark_seg(gs[L], x, y, x, y, rad)
            if yum:
                sitems.append((t, None, x, y, x, y, rad))
        else:
            L = t.GetLayer()
            if L not in grids:
                continue
            rad = T(t.GetWidth()) / 2 + hw + max(clr_own, oc) + PAY
            x0, y0, x1, y1 = T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)
            mark_seg(gs[L], x0, y0, x1, y1, rad)
            if yum:
                sitems.append((t, L, x0, y0, x1, y1, rad))
    if soft:
        return grids, sgrids, sitems
    return grids


def kesisen(path, layers, sitems, via_r, hw):
    """Yolun ustunden gectigi yumusak (sokulecek) ogelerin indeksleri."""
    hit = set()
    pts = [(layers[s[0]], xy(s[1], s[2]), 0.0) for s in path]
    for a, b in zip(path, path[1:]):
        if a[0] != b[0]:
            pts.append((None, xy(b[1], b[2]), max(0.0, via_r - hw)))
    for L, (x, y), ek in pts:
        for k, (t, tl, x0, y0, x1, y1, rad) in enumerate(sitems):
            if L is not None and tl is not None and tl != L:
                continue
            if min(x0, x1) - rad - ek > x or max(x0, x1) + rad + ek < x or \
               min(y0, y1) - rad - ek > y or max(y0, y1) + rad + ek < y:
                continue
            if seg_dist(x, y, x0, y0, x1, y1) <= rad + ek:
                hit.add(k)
    return hit


def groups_of(netname):
    """Agin ogelerini birlesik gruplara ayirir: [[(tip, nesne), ...], ...].
    Baglanti KiCad'in kendi baglanti verisinden alinir (GetConnectedItems). Ilk surumdeki elle birlestirme
    bazi Freerouting parcalarini bagli sanip yolu bagsiz bir uca goturuyordu (taslak 5, BIAS_TOP/R27)."""
    nc = board.FindNet(netname).GetNetCode()
    items = []
    for p in board.GetPads():
        if p.GetNetCode() == nc:
            items.append(("pad", p))
    for t in board.GetTracks():
        if t.GetNetCode() == nc:
            items.append(("via" if t.Type() == pcbnew.PCB_VIA_T else "trk", t))
    board.BuildConnectivity()
    conn = board.GetConnectivity()
    idx = {o.m_Uuid.AsString(): k for k, (_, o) in enumerate(items)}
    parent = list(range(len(items)))
    extra = {}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    # Not (30 Kas.): GetConnectedItems agin TUM kumesini dondurur; KiCad Python baglantisi R53/R54 +5V grubunu
    # bagli sayarken kicad-cli DRC kopuk gordu. Boyle bir fark cikarsa DRC esas alinir, el_yol "tamam" der.
    for k, (_, o) in enumerate(items):
        for c in conn.GetConnectedItems(o):
            u = c.m_Uuid.AsString()
            if u not in idx:                       # dokum bolgesi vb.: ara dugum
                if u not in extra:
                    extra[u] = len(parent)
                    parent.append(len(parent))
                j = extra[u]
            else:
                j = idx[u]
            parent[find(k)] = find(j)
    grp = {}
    for k in range(len(items)):
        grp.setdefault(find(k), []).append(items[k])
    return list(grp.values())


def groups_of_eski(netname):
    """Eski elle birlestirme (yalniz karsilastirma icin; kullanilmiyor)."""
    nc = board.FindNet(netname).GetNetCode()
    items = []
    for p in board.GetPads():
        if p.GetNetCode() == nc:
            items.append(("pad", p))
    for t in board.GetTracks():
        if t.GetNetCode() == nc:
            items.append(("via" if t.Type() == pcbnew.PCB_VIA_T else "trk", t))
    zones = [z for z in board.Zones() if z.GetNetCode() == nc and not z.GetIsRuleArea()]
    parent = list(range(len(items) + len(zones)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    def pts(k):
        tip, o = items[k]
        if tip == "pad":
            return [(o.GetPosition(), [L for L in ALL_CU if o.IsOnLayer(L)])]
        if tip == "via":
            return [(o.GetPosition(), ALL_CU)]
        return [(o.GetStart(), [o.GetLayer()]), (o.GetEnd(), [o.GetLayer()])]

    for a in range(len(items)):
        for pa, la in pts(a):
            for b in range(len(items)):
                if a == b:
                    continue
                tb, ob = items[b]
                if tb == "pad":
                    if any(ob.IsOnLayer(L) for L in la) and ob.HitTest(pa):
                        union(a, b)
                elif tb == "via":
                    if math.hypot(T(pa.x - ob.GetPosition().x), T(pa.y - ob.GetPosition().y)) <= via_w_of(ob) / 2:
                        union(a, b)
                elif ob.GetLayer() in la and seg_dist(T(pa.x), T(pa.y), T(ob.GetStart().x), T(ob.GetStart().y),
                                                      T(ob.GetEnd().x), T(ob.GetEnd().y)) <= T(ob.GetWidth()) / 2:
                    union(a, b)
            for zi, z in enumerate(zones):
                for L in la:
                    if z.IsOnLayer(L) and z.HitTestFilledArea(L, pa):
                        union(a, len(items) + zi)
    grp = {}
    for k in range(len(items)):
        grp.setdefault(find(k), []).append(items[k])
    return list(grp.values())


def group_cells(group, grids, layers):
    """Grubun bakirinin icindeki izgara hucreleri (katman indeksiyle). (serbest, hepsi, temsil noktalari)"""
    li = {L: k for k, L in enumerate(layers)}
    allc, rep = set(), []
    for tip, o in group:
        if tip == "pad":
            b = o.GetBoundingBox()
            i0, j0 = cell(T(b.GetX()), T(b.GetY()))
            i1, j1 = cell(T(b.GetRight()), T(b.GetBottom()))
            ls = [L for L in layers if o.IsOnLayer(L) or o.GetDrillSize().x > 0]
            for j in range(j0, j1 + 1):
                for i in range(i0, i1 + 1):
                    x, y = xy(i, j)
                    if o.HitTest(pcbnew.VECTOR2I(mm(x), mm(y))):
                        for L in ls:
                            allc.add((li[L], i, j))
            rep.append((T(o.GetPosition().x), T(o.GetPosition().y)))
        elif tip == "via":
            i, j = cell(T(o.GetPosition().x), T(o.GetPosition().y))
            for L in layers:
                allc.add((li[L], i, j))
            rep.append((T(o.GetPosition().x), T(o.GetPosition().y)))
        else:
            L = o.GetLayer()
            if L not in li:
                continue
            x0, y0, x1, y1 = T(o.GetStart().x), T(o.GetStart().y), T(o.GetEnd().x), T(o.GetEnd().y)
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / RES))
            half = T(o.GetWidth()) / 2
            for k in range(n + 1):
                x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
                i, j = cell(x, y)
                cx, cy = xy(i, j)
                if seg_dist(cx, cy, x0, y0, x1, y1) <= half:
                    allc.add((li[L], i, j))
            rep += [(x0, y0), (x1, y1)]
    free = {s for s in allc if not grids[layers[s[0]]][s[2] * NX + s[1]]}
    return free, allc, rep


def astar(grids, layers, starts, goals, gpts, via_cost, via_r, hw, soft=None, soft_cost=25.0):
    """via_r: via BAKIR yaricapi. Izgaradaki bos hucre zaten 'hw + aralik + pay' kadar uzak oldugundan
    via merkezinin cevresinde yalniz (via_r - hw) kadar bos hucre aranir. (Ilk surum araligi iki kez
    sayiyordu: via ~0,35 mm fazla uzak isteniyordu, sik bolgelerde 'yol yok' cikiyordu.)"""
    k_via = max(0, int(math.ceil((via_r - hw) / RES)))
    disk = [(di, dj) for dj in range(-k_via, k_via + 1) for di in range(-k_via, k_via + 1)
            if di * di + dj * dj <= k_via * k_via]
    via_cache = {}

    def via_ok(i, j):
        key = i * NY + j
        if key in via_cache:
            return via_cache[key]
        ok = True
        for L in layers:
            g = grids[L]
            for di, dj in disk:
                ii, jj = i + di, j + dj
                if not (0 <= ii < NX and 0 <= jj < NY) or g[jj * NX + ii]:
                    ok = False
                    break
            if not ok:
                break
        via_cache[key] = ok
        return ok

    def h(i, j):
        if not gpts:
            return 0.0
        x, y = xy(i, j)
        return min(math.hypot(x - gx, y - gy) for gx, gy in gpts) / RES

    openq, best, prev = [], {}, {}
    for s in starts:
        best[s] = 0.0
        heapq.heappush(openq, (h(s[1], s[2]), 0.0, s))
    moves = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
             (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    n_exp = 0
    while openq:
        f, gc, s = heapq.heappop(openq)
        if gc > best.get(s, 1e18):
            continue
        if s in goals:
            path = [s]
            while s in prev:
                s = prev[s]
                path.append(s)
            return path[::-1]
        n_exp += 1
        if n_exp > 8_000_000:
            print("  (A* adim siniri doldu)")
            return None
        lk, i, j = s
        g = grids[layers[lk]]
        sg = soft[layers[lk]] if soft is not None else None
        for di, dj, c in moves:
            ii, jj = i + di, j + dj
            if not (0 <= ii < NX and 0 <= jj < NY):
                continue
            ns = (lk, ii, jj)
            if g[jj * NX + ii] and ns not in goals:
                continue
            ng = gc + c
            if sg is not None and sg[jj * NX + ii]:
                ng += soft_cost
            if ng < best.get(ns, 1e18):
                best[ns] = ng
                prev[ns] = s
                heapq.heappush(openq, (ng + h(ii, jj), ng, ns))
        if len(layers) > 1 and via_ok(i, j):
            vpen = 0.0
            if soft is not None and any(soft[L][(j + dj) * NX + i + di] for L in layers for di, dj in disk
                                        if 0 <= i + di < NX and 0 <= j + dj < NY):
                vpen = 2 * soft_cost
            for lk2 in range(len(layers)):
                if lk2 == lk:
                    continue
                ns = (lk2, i, j)
                ng = gc + via_cost + vpen
                if ng < best.get(ns, 1e18):
                    best[ns] = ng
                    prev[ns] = s
                    heapq.heappush(openq, (ng + h(i, j), ng, ns))
    return None


def emit(path, layers, nc, w, via_w, via_d, lock=True):
    runs, vias = [[path[0]]], []
    for s in path[1:]:
        if s[0] != runs[-1][-1][0]:
            vias.append(xy(s[1], s[2]))
            runs.append([s])
        else:
            runs[-1].append(s)
    n_seg, length = 0, 0.0
    for run in runs:
        L = layers[run[0][0]]
        pts = [run[0]]
        for a, b, c in zip(run, run[1:], run[2:]):
            if (b[1] - a[1], b[2] - a[2]) != (c[1] - b[1], c[2] - b[2]):
                pts.append(b)
        pts.append(run[-1])
        for a, b in zip(pts, pts[1:]):
            if (a[1], a[2]) == (b[1], b[2]):
                continue
            (xa, ya), (xb, yb) = xy(a[1], a[2]), xy(b[1], b[2])
            t = pcbnew.PCB_TRACK(board)
            t.SetStart(pcbnew.VECTOR2I(mm(xa), mm(ya)))
            t.SetEnd(pcbnew.VECTOR2I(mm(xb), mm(yb)))
            t.SetWidth(mm(w))
            t.SetLayer(L)
            t.SetNetCode(nc)
            t.SetLocked(lock)
            board.Add(t)
            n_seg += 1
            length += math.hypot(xb - xa, yb - ya)
    for x, y in vias:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        v.SetWidth(mm(via_w))
        v.SetDrill(mm(via_d))
        v.SetNetCode(nc)
        v.SetLocked(lock)
        board.Add(v)
    return n_seg, len(vias), length


def tani_png(path, grids, layers, starts, goals):
    """Tani resmi: katmanlar yan yana. siyah=engel, beyaz=serbest, yesil=baslangic, kirmizi=hedef,
    mavi=baslangictan ulasilabilen serbest alan (via yok)."""
    import os
    import struct
    import zlib
    reach = set()
    stack = list(starts)
    while stack:
        s = stack.pop()
        if s in reach:
            continue
        reach.add(s)
        lk, i, j = s
        g = grids[layers[lk]]
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ii, jj = i + di, j + dj
            if 0 <= ii < NX and 0 <= jj < NY and not g[jj * NX + ii] and (lk, ii, jj) not in reach:
                stack.append((lk, ii, jj))
    # hedefin cevresi (+-8 mm) kirpilir, 3 kat buyutulur
    gi = [s[1] for s in goals] or [NX // 2]
    gj = [s[2] for s in goals] or [NY // 2]
    m = int(8 / RES)
    i0, i1 = max(0, min(gi) - m), min(NX, max(gi) + m)
    j0, j1 = max(0, min(gj) - m), min(NY, max(gj) + m)
    Z = 3
    nxw = i1 - i0
    Wp = (nxw * len(layers) + 4 * (len(layers) - 1)) * Z
    rows = []
    for j in range(j0, j1):
        row = bytearray(b"\x00")
        for lk, L in enumerate(layers):
            g = grids[L]
            for i in range(i0, i1):
                s = (lk, i, j)
                if s in starts:
                    px = (0, 200, 0)
                elif s in goals:
                    px = (230, 0, 0)
                elif s in reach:
                    px = (120, 160, 255)
                elif g[j * NX + i]:
                    px = (30, 30, 30)
                else:
                    px = (255, 255, 255)
                row += bytes(px) * Z
            if lk < len(layers) - 1:
                row += b"\xff\xff\x00" * 4 * Z
        rows += [bytes(row)] * Z
    raw = b"".join(rows)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", Wp, (j1 - j0) * Z, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(reach), any(s in goals for s in reach)


class _Duzlem:
    """Hedef kumesi: In1 GND duzleminin bos (baska ag bakirindan uzak) her hucresi + In1'e dolu bagli
    GND THT pedlerinin bakiri (her katmanda)."""

    def __init__(self, k, g, extra=()):
        self.k, self.g, self.extra = k, g, set(extra)

    def __contains__(self, s):
        return (s[0] == self.k and not self.g[s[2] * NX + s[1]]) or s in self.extra


def gnd_adacik(w=0.4):
    """GND dokum adaciklari: her adacigin (ana gruba bagli olmayan GND ogeleri) pedinden In1 duzlemine en yakin
    viayi ve kisa yolu bulur. Arama kucuk adaciktan baslar (Dijkstra), duzleme varinca biter."""
    net = board.FindNet("GND")
    nc = net.GetNetCode()
    lay = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
    hw, clr = w / 2, CLS["Default"][1]
    # Not: KiCad'in GetConnectedItems'i bir dokum bolgesini (tum adaciklariyla) TEK dugum sayar; adaciklar
    # burada dokumun doldurulmus parcalari (outline) uzerinden tek tek ele alinir.
    if SOK:
        grids, sgrids, sitems = build_grids(nc, hw, clr, lay, soft=True)
    else:
        grids, sgrids, sitems = build_grids(nc, hw, clr, lay), None, []
    sokulen, kurban = set(), set()
    # GND THT pedleri: bakirlari hedef (In1'e dolu bagli); delikleri via icin engel (delik-delik araligi).
    # In1 izgarasina isaretlenir: via_ok tum katmanlara baktigindan via bu deliklere yaklasamaz.
    tht_cells = set()
    for p in board.GetPads():
        if p.GetNetCode() != nc or p.GetDrillSize().x <= 0:
            continue
        b_ = p.GetBoundingBox()
        x0, y0, x1, y1 = T(b_.GetX()), T(b_.GetY()), T(b_.GetRight()), T(b_.GetBottom())
        ia, ja = cell(x0, y0)
        ib, jb = cell(x1, y1)
        for j in range(ja, jb + 1):
            for i in range(ia, ib + 1):
                x_, y_ = xy(i, j)
                if p.HitTest(pcbnew.VECTOR2I(mm(x_), mm(y_))):
                    for k_ in (0, 2, 3):
                        tht_cells.add((k_, i, j))
        mark_rect(grids[pcbnew.In1_Cu], x0 - 0.6, y0 - 0.6, x1 + 0.6, y1 + 0.6)
    for t in board.GetTracks():          # mevcut GND vialarina delik-delik araligi
        if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == nc:
            x_, y_ = T(t.GetPosition().x), T(t.GetPosition().y)
            mark_seg(grids[pcbnew.In1_Cu], x_, y_, x_, y_, via_w_of(t) / 2 + 0.35)
    plane = _Duzlem(1, grids[pcbnew.In1_Cu], tht_cells)
    anchors = [t.GetPosition() for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == nc]
    anchors += [p.GetPosition() for p in board.GetPads() if p.GetNetCode() == nc and p.GetDrillSize().x > 0]
    rep, ok, bad, n_is = [], 0, [], 0
    # EL_YOL_ADA="U8.8": yalniz bu pedi iceren adacik (tek tek sokup kurbanlari ayri onarmak icin; ada_tek.py)
    secili = None
    if os.environ.get("EL_YOL_ADA"):
        ref_, _, num_ = os.environ["EL_YOL_ADA"].partition(".")
        secili = board.FindFootprintByReference(ref_).FindPadByNumber(num_).GetPosition()
    for z in [z for z in board.Zones() if z.GetNetCode() == nc and z.GetLayer() != pcbnew.In1_Cu]:
        L = z.GetLayer()
        lk = lay.index(L)
        ps = z.GetFilledPolysList(L)
        for oi in range(ps.OutlineCount()):
            ch = ps.Outline(oi)
            if secili is not None and not ch.PointInside(secili):
                continue
            if any(ch.PointInside(a) for a in anchors):
                continue
            n_is += 1
            bb_ = ch.BBox()
            ia, ja = cell(T(bb_.GetX()), T(bb_.GetY()))
            ib, jb = cell(T(bb_.GetRight()), T(bb_.GetBottom()))
            starts = set()
            for j in range(max(0, ja), min(NY - 1, jb) + 1):
                for i in range(max(0, ia), min(NX - 1, ib) + 1):
                    x_, y_ = xy(i, j)
                    if not grids[L][j * NX + i] and ch.PointInside(pcbnew.VECTOR2I(mm(x_), mm(y_))):
                        starts.add((lk, i, j))
            where = f"{board.GetLayerName(L)} ({T(bb_.GetX()):.1f}..{T(bb_.GetRight()):.1f}, " \
                    f"{T(bb_.GetY()):.1f}..{T(bb_.GetBottom()):.1f})"
            if not starts:
                bad.append(where + " ic hucre yok")
                continue
            path = astar(grids, lay, starts, plane, [], 2.0, 0.3, hw, soft=sgrids)
            if path is None:
                bad.append(where)
                continue
            if SOK:
                for k in kesisen(path, lay, sitems, 0.3, hw) - sokulen:   # ayni ogeyi iki kez sokme
                    kurban.add(sitems[k][0].GetNetname())
                    board.Remove(sitems[k][0])
                    sokulen.add(k)
            emit(path, lay, nc, w, 0.6, 0.3, lock=False)
            for a_, b2 in zip(path, path[1:]):     # yeni via da sonrakiler icin delik engeli
                if a_[0] != b2[0]:
                    x_, y_ = xy(b2[1], b2[2])
                    mark_seg(grids[pcbnew.In1_Cu], x_, y_, x_, y_, 0.3 + 0.35)
            vx, vy = xy(path[-1][1], path[-1][2])
            anchors.append(pcbnew.VECTOR2I(mm(vx), mm(vy)))
            ok += 1
    rep.append(f"GND adacik: {n_is} kopuk parca, {ok} baglandi, {len(bad)} kaldi")
    if kurban:
        rep.append(f"GND: {len(sokulen)} parca sokuldu")
        rep.append("SOKULEN: " + ",".join(sorted(kurban)))
    for d in bad[:15]:
        rep.append("  kalan: " + d)
    return rep


def gnd_fanout(w=0.3, katmanlar=(pcbnew.B_Cu,)):
    """Sinyallerden ONCE: verilen yuzdeki her SMD GND pedine kisa kol + In1 duzlemine via (kilitli).
    Taslak 7 denemesinde sinyaller once cizilince alt yuz kontrol seridindeki 8 GND pedine (U8.8, U11.7, U12.7,
    U12.11/12, U15.3, C30.2, R57.2, R38.2) via yeri kalmadi; sokerek baglamak 19 sinyali sokup yakinsamayan
    zincir baslatti. Fanout yeri once ayirir, Freerouting sinyalleri etrafindan cizer."""
    nc = board.FindNet("GND").GetNetCode()
    lay = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
    hw = w / 2
    grids = build_grids(nc, hw, CLS["Default"][1], lay)
    In1 = grids[pcbnew.In1_Cu]
    for p in board.GetPads():                   # GND THT delikleri: delik-delik araligi (via yaklasamaz)
        if p.GetNetCode() == nc and p.GetDrillSize().x > 0:
            b_ = p.GetBoundingBox()
            mark_rect(In1, T(b_.GetX()) - 0.6, T(b_.GetY()) - 0.6, T(b_.GetRight()) + 0.6, T(b_.GetBottom()) + 0.6)
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == nc:
            x_, y_ = T(t.GetPosition().x), T(t.GetPosition().y)
            mark_seg(In1, x_, y_, x_, y_, via_w_of(t) / 2 + 0.35)
    plane = _Duzlem(1, In1)
    pads = [p for p in board.GetPads() if p.GetNetCode() == nc and p.GetDrillSize().x <= 0
            and any(p.IsOnLayer(L) for L in katmanlar)]
    ok, bad, toplam = 0, [], 0.0
    for p in sorted(pads, key=lambda p: (T(p.GetPosition().x), T(p.GetPosition().y))):
        ad = f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}"
        fr, al, _ = group_cells([("pad", p)], grids, lay)
        starts = fr or al
        path = astar(grids, lay, starts, plane, [], 2.0, 0.3, hw) if starts else None
        if path is None:
            bad.append(ad)
            continue
        _, _, ln = emit(path, lay, nc, w, 0.6, 0.3, lock=True)
        toplam += ln
        for a_, b2 in zip(path, path[1:]):
            if a_[0] != b2[0]:
                x_, y_ = xy(b2[1], b2[2])
                mark_seg(In1, x_, y_, x_, y_, 0.3 + 0.35)     # delik araligi
                for L in (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):  # via bakiri: sonraki kollar gecmesin
                    mark_seg(grids[L], x_, y_, x_, y_, 0.3 + hw + CLS["Default"][1] + PAY)
        ok += 1
    rep = [f"GND fanout: {len(pads)} SMD ped, {ok} via, kol toplami {toplam:.1f} mm, {len(bad)} olmadi"]
    if bad:
        rep.append("  olmayan: " + ",".join(bad))
    return rep


import os as _os
TANI = _os.environ.get("EL_YOL_TANI")
layers_all = [LMAP[k] for k in LAYER_ARG]
report = []
if NETS == ["GND_FANOUT"]:
    report += gnd_fanout(W_OVR.get("GND_FANOUT", 0.3))
    NETS = []
if NETS == ["GND"]:
    report += gnd_adacik(W_OVR.get("GND", 0.4))
    NETS = []
for netname in NETS:
    net = board.FindNet(netname)
    if net is None:
        report.append(f"{netname}: ag yok")
        continue
    nc = net.GetNetCode()
    c = cls_of(netname)
    w0, clr = CLS[c]
    power = c in POWER
    layers = [L for L in layers_all if not (power and L == pcbnew.In2_Cu)]
    # dusuk akimli sinyalde 0,6/0,3 via (sik SMD kumelerinde 0,8'lik yer kalmiyor; JLC 4 kat min 0,45/0,2 [V])
    via_w, via_d = (1.2, 0.6) if power else (0.6, 0.3)
    via_cost = 400.0 if power else 15.0
    w0 = W_OVR.get(netname, w0)
    # dusuk akimli sinyalde son care 0,2 mm (kart alt siniri 0,15 mm; JLC 4 kat 0,09 mm [V])
    widths = [w0] + [x for x in ((2.5, 2.0, 1.6) if power else (0.4, 0.3, 0.2)) if x < w0]
    yasak = YASAK and netname not in LPF_YERLI and netname != "GND"
    if YENIDEN and c in ("Default", "BESLEME"):
        eski = [t for t in board.GetTracks() if t.GetNetCode() == nc]
        L_eski = sum(T(t.GetLength()) for t in eski if t.Type() != pcbnew.PCB_VIA_T)
        for t in eski:
            board.Remove(t)
        report.append(f"{netname}: yeniden - {len(eski)} oge silindi (eski boy {L_eski:.1f} mm)")
        pcbnew.SaveBoard(PCB, board)
        board = pcbnew.LoadBoard(PCB)
        net = board.FindNet(netname)
        nc = net.GetNetCode()
    # pede bagli olmayan kilitsiz artik parcalar (Freerouting kalintisi) sahte hedef olur: once sil
    dead = [o for g in groups_of(netname) if not any(t == "pad" for t, _ in g)
            for t, o in g if not o.IsLocked()]
    for o in dead:
        board.Remove(o)
    if dead:
        report.append(f"{netname}: {len(dead)} bagsiz artik parca silindi")
        # board.Remove'dan sonra SWIG GetTracks() guvenilmez (route_pcb'de de goruldu): engel izgarasi bozuk
        # cikiyor ve hicbir yol bulunamiyordu ("ayni surecte sonuc degisiyor" gizeminin nedeni). Kaydet + yeniden yukle.
        pcbnew.SaveBoard(PCB, board)
        board = pcbnew.LoadBoard(PCB)
        net = board.FindNet(netname)
        nc = net.GetNetCode()
    for _ in range(8):
        grps = groups_of(netname)
        if len(grps) <= 1:
            report.append(f"{netname}: tamam (tek grup)")
            break
        done = False
        for w in widths:
            hw = w / 2
            if SOK:
                grids, sgrids, sitems = build_grids(nc, hw, clr, layers, soft=True, yasak=yasak)
            else:
                grids, sgrids, sitems = build_grids(nc, hw, clr, layers, yasak=yasak), None, []
            cells = [group_cells(g, grids, layers) for g in grps]
            # ayni agin dokum alani (or. In2 +5V) ona bagli grubun hucresi sayilir: via alana inerse baglanir
            for z in [z for z in board.Zones() if z.GetNetCode() == nc and not z.GetIsRuleArea()]:
                zl = [L for L in layers if z.IsOnLayer(L)]
                if not zl:
                    continue
                for k, g in enumerate(grps):
                    if not any(t != "pad" and z.HitTestFilledArea(zl[0], o.GetPosition() if t == "via"
                                                                    else o.GetStart()) for t, o in g):
                        continue
                    zb = z.GetBoundingBox()
                    ia, ja = cell(T(zb.GetX()), T(zb.GetY()))
                    ib, jb = cell(T(zb.GetRight()), T(zb.GetBottom()))
                    fr, al, rp = cells[k]
                    for L in zl:
                        lk, g_ = layers.index(L), grids[L]
                        for j in range(max(0, ja), min(NY - 1, jb) + 1):
                            for i in range(max(0, ia), min(NX - 1, ib) + 1):
                                x_, y_ = xy(i, j)
                                if not g_[j * NX + i] and z.HitTestFilledArea(L, pcbnew.VECTOR2I(mm(x_), mm(y_))):
                                    fr.add((lk, i, j))
                                    al.add((lk, i, j))
                    break
            # en buyuk grup baslangic, digerleri hedef
            order = sorted(range(len(grps)), key=lambda k: -len(cells[k][1]))
            s_free, s_all, _ = cells[order[0]]
            starts = s_free or s_all
            goals, gpts = set(), []
            for k in order[1:]:
                f_, a_, r_ = cells[k]
                goals |= (f_ or a_)
                gpts += r_
            if TANI:
                n_r, hit = tani_png(f"{TANI}_{netname}_{w}.png", grids, layers, starts, goals)
                report.append(f"  tani {netname} {w} mm: {len(grps)} grup, baslangic {len(starts)} "
                              f"(serbest {len(s_free)}), hedef {len(goals)}, ulasilan {n_r}, hedefe varir={hit}")
                for k in order:
                    f_, a_, r_ = cells[k]
                    report.append(f"    grup {k}: {len(a_)} hucre, {len(f_)} serbest, ornek {r_[:2]}")
            if not starts or not goals:
                continue
            path = astar(grids, layers, starts, goals, gpts, via_cost, via_w / 2, hw, soft=sgrids)
            if path is None:
                report.append(f"{netname}: {w} mm ile yol yok")
                continue
            if SOK:
                hit = kesisen(path, layers, sitems, via_w / 2, hw)
                if hit:
                    kurban = sorted({sitems[k][0].GetNetname() for k in hit})
                    for k in hit:
                        board.Remove(sitems[k][0])
                    report.append(f"{netname}: {len(hit)} parca sokuldu")
                    report.append("SOKULEN: " + ",".join(kurban))
                    pcbnew.SaveBoard(PCB, board)       # Remove sonrasi SWIG guvenilmez: kaydet + yukle
                    board = pcbnew.LoadBoard(PCB)
            # guc ve BESLEME yollari kilitli; sinyal yollari sonraki sokerek yonlendirmede sokulebilsin
            n_seg, n_via, ln = emit(path, layers, nc, w, via_w, via_d, lock=power or c == "BESLEME")
            lay = sorted(set(board.GetLayerName(layers[s[0]]) for s in path))
            a, b = xy(path[0][1], path[0][2]), xy(path[-1][1], path[-1][2])
            report.append(f"{netname}: ({a[0]:.1f},{a[1]:.1f})->({b[0]:.1f},{b[1]:.1f}) {ln:.1f} mm, "
                          f"{n_seg} parca, {n_via} via, genislik {w} mm, {lay}")
            done = True
            break
        if not done:
            report.append(f"{netname}: BAGLANAMADI ({len(grps)} grup kaldi)")
            break

filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
pcbnew.SaveBoard(PCB, board)
print("\n".join(report))
