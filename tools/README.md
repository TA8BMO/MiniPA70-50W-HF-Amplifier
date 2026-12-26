# Tools

Python scripts used during the design. Most run under KiCad 10's bundled Python
(`python.exe -I script.py ...`), because they use the `pcbnew` module.

Useful entry points:

- `rev2_hesap.py`: power stage, equalizer and bias calculations (output in `REV2_HESAP_SONUC.txt`)
- `lpf_v2.py`, `lpf_analiz.py`: elliptic LPF design and analysis
- `lpf_telafi2.py`: corrects the LPF capacitor values for the trace capacitance measured from the board
- `sabit_lpf.py`: the fixed 36 MHz low-pass filter after the relay bank
- `bom_uret.py`, `cpl_uret.py`: generate the BOM and pick-and-place files
- `kontrol.py`: board sanity checks

The other scripts are one-off layout edits kept for traceability. They were written
for a specific draft and may not run against the current board without changes.
Comments are in Turkish.
