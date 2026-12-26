"""Kontrol seridi analizi (salt okuma): seritteki parcalar, alt yuz dolulugu, kartta bos alt yuz alanlari."""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
T = pcbnew.ToMM
W, H, R = 189.0, 106.0, 1.0


def crt(f):
    ps = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    if ps.OutlineCount():
        bb = ps.BBox()
        return T(bb.GetX()), T(bb.GetY()), T(bb.GetRight()), T(bb.GetBottom())
    bb = f.GetBoundingBox(False, False)
    return T(bb.GetX()), T(bb.GetY()), T(bb.GetRight()), T(bb.GetBottom())


NX, NY = int(W / R), int(H / R)
occ = [[0] * NX for _ in range(NY)]       # alt yuz: SMD avlusu ya da THT ped -> dolu
for f in b.GetFootprints():
    if f.IsFlipped():
        x0, y0, x1, y1 = crt(f)
        for j in range(max(0, int(y0)), min(NY, int(y1) + 1)):
            for i in range(max(0, int(x0)), min(NX, int(x1) + 1)):
                occ[j][i] = 1
    for p in f.Pads():
        if p.GetDrillSize().x > 0:
            bb = p.GetBoundingBox()
            for j in range(max(0, int(T(bb.GetY())) - 1), min(NY, int(T(bb.GetBottom())) + 2)):
                for i in range(max(0, int(T(bb.GetX())) - 1), min(NX, int(T(bb.GetRight())) + 2)):
                    occ[j][i] = 1
for j in list(range(0, 3)) + list(range(NY - 3, NY)):
    occ[j] = [1] * NX
for row in occ:
    row[0:3] = [1, 1, 1]
    row[NX - 3:NX] = [1, 1, 1]

print("== seritteki alt yuz parcalari (x<125, y>82):")
tot = 0
parts = []
for f in b.GetFootprints():
    x0, y0, x1, y1 = crt(f)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if cx < 125 and cy > 82 and f.IsFlipped():
        a = (x1 - x0) * (y1 - y0)
        tot += a
        parts.append((f.GetReference(), round(cx, 1), round(cy, 1), round(x1 - x0, 1), round(y1 - y0, 1)))
parts.sort()
print(len(parts), "parca, avlu alani toplami", round(tot), "mm2; serit alani ~", round(123 * 20), "mm2")
print(" ".join(f"{r}({w}x{h}@{x},{y})" for r, x, y, w, h in parts))


def largest(occ):
    best = (0, None)
    hgt = [0] * NX
    for j in range(NY):
        for i in range(NX):
            hgt[i] = hgt[i] + 1 if not occ[j][i] else 0
        st = []
        for i in range(NX + 1):
            hh = hgt[i] if i < NX else 0
            start = i
            while st and st[-1][1] >= hh:
                s, sh = st.pop()
                a = sh * (i - s)
                if a > best[0]:
                    best = (a, (s, j - sh + 1, i - 1, j))
                start = s
            st.append((start, hh))
    return best


print("== bos alt yuz dikdortgenleri (mm, 1 mm izgara):")
for k in range(12):
    a, r = largest(occ)
    if not r or a < 30:
        break
    i0, j0, i1, j1 = r
    print(f"  x {i0}-{i1 + 1}, y {j0}-{j1 + 1}: {i1 - i0 + 1} x {j1 - j0 + 1} = {a} mm2")
    for j in range(j0, j1 + 1):
        for i in range(i0, i1 + 1):
            occ[j][i] = 1
