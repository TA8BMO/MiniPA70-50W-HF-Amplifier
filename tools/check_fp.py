"""Netlistteki her parcanin footprint'ini dogrular: dosya var mi, netlistte kullanilan
her pin numarasi footprint'te ped olarak var mi.

Kullanim: python -I check_fp.py <netlist> <kicad_footprints_klasoru> <proje_pretty_klasoru>
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

net, kdir, pdir = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
txt = open(net, encoding="utf-8").read()

fps = {}
for m in re.finditer(r'\(comp\s+\(ref "([^"]+)"\)(.*?)\n\t\t\)', txt, re.S):
    f = re.search(r'\(footprint "([^"]*)"\)', m.group(2))
    fps[m.group(1)] = f.group(1) if f else ""

pins = defaultdict(set)
for b in re.split(r'\n\s*\(net\s', txt)[1:]:
    for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', b):
        pins[r].add(p)

cache = {}
problems = []
for ref, fp in sorted(fps.items()):
    if not fp or ":" not in fp:
        problems.append(f"{ref}: footprint yok")
        continue
    lib, name = fp.split(":", 1)
    path = (pdir if lib == "minipa70" else kdir / f"{lib}.pretty") / f"{name}.kicad_mod"
    if not path.exists():
        problems.append(f"{ref}: dosya yok {fp}")
        continue
    if path not in cache:
        cache[path] = set(re.findall(r'\(pad "([^"]*)"', path.read_text(encoding="utf-8")))
    missing = sorted(p for p in pins[ref] if p not in cache[path])
    if missing:
        problems.append(f"{ref} ({fp}): pedi olmayan pin {missing}")
print(f"parca {len(fps)}, footprint dosyasi {len(cache)}")
print("sorunlar:" if problems else "sorun yok")
for p in problems:
    print("  " + p)
