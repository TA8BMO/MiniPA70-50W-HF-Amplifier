# Firmware (planned)

Arduino Nano firmware has not been written yet. Planned functions:

- OLED display: supply voltage (A3), current (INA180, A2), forward/reflected power and SWR (A0/A1), temperature (NTC, A6)
- Band selection and LPF relay control (74HC595 + ULN2803)
- RF-sensed and PTT TX/RX switching with an adjustable hang time
- SWR, temperature and over-current protection; fan control
- A duty-cycle limit for long continuous carriers (the LPF cores heat up)
