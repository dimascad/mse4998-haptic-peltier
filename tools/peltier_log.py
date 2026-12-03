#!/usr/bin/env python3
"""Peltier logger. Run: ~/miniforge3/bin/python3 peltier_log.py [port]

Type a reading as:  V I Thot Tcold   (DP100 volts, DP100 amps, FLIR hot face C, cold face C)
  e.g.  0.3 0.52 31.2 22.5
Other input is sent to the board: a / b (direction), p<0-100>, o (off), s (status).
Every reading gets an elapsed-time stamp, so one file covers V sweeps and T-vs-time runs.
Safety: V > 1.0 is refused; I > 0.7 A turns the drive off. q quits (drive off).
"""
import csv, glob, sys, time, datetime, pathlib
import serial

V_MAX, I_MAX = 1.0, 0.7
port = sys.argv[1] if len(sys.argv) > 1 else glob.glob('/dev/cu.usbmodem*')[0]
s = serial.Serial(port, 115200, timeout=0.3)
out = pathlib.Path(__file__).parent / 'data'
out.mkdir(exist_ok=True)
path = out / f"peltier_{datetime.datetime.now():%Y%m%d_%H%M%S}.csv"
t0 = time.time()
direction = 'a'


def send(cmd):
    s.write((cmd + '\n').encode())
    time.sleep(0.3)
    return s.read(500).decode(errors='ignore').strip().splitlines()[-1:] or ['']


print(path)
print(send('s')[0])
with open(path, 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['t_s', 'dir', 'V_V', 'I_A', 'P_W', 'R_ohm', 'T_hot_C', 'T_cold_C', 'dT_C'])
    try:
        while True:
            line = input('> ').strip()
            if not line:
                continue
            if line == 'q':
                break
            parts = line.split()
            try:
                v, i, th, tc = map(float, parts)
            except ValueError:
                if parts[0] in ('a', 'b'):
                    direction = parts[0]
                print(send(line)[0])
                continue
            if v > V_MAX:
                print(f'REFUSED: {v} V exceeds {V_MAX} V limit. Lower the supply.')
                continue
            w.writerow([f'{time.time() - t0:.0f}', direction, v, i, f'{v * i:.3f}',
                        f'{v / i:.3f}' if i else '', th, tc, f'{th - tc:.1f}'])
            f.flush()
            print(f'logged  P={v * i:.2f} W  dT={th - tc:.1f} C')
            if i > I_MAX:
                print(send('o')[0])
                print(f'!!! I={i} A > {I_MAX} A: drive OFF. Lower the supply before continuing.')
    finally:
        print(send('o')[0])
print('saved', path)
