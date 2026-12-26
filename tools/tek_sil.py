"""uuid listesindeki tek bir yol/via'yi siler. Kullanim: python tek_sil.py kart uuid"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
s = [t for t in b.GetTracks() if t.m_Uuid.AsString() == sys.argv[2]]
for t in s:
    print("sil", t.GetNetname())
    b.Remove(t)
pcbnew.SaveBoard(sys.argv[1], b)
