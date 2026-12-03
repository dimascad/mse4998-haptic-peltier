#!/usr/bin/env python3
"""Live logger. Holds the serial port, writes every thermistor line to a CSV, and forwards commands
that are appended (one per line) to /tmp/peltier_cmd.txt, logging each as an event row.
Run: ~/miniforge3/bin/python3 live_log.py [seconds]"""
import csv, glob, os, sys, time, datetime, pathlib, serial
dur = float(sys.argv[1]) if len(sys.argv) > 1 else 1200
RF = float(sys.argv[2]) if len(sys.argv) > 2 else 10000.0   # actual fixed resistor in ohms (thermistor to GND)
import math
def tc(mv):
    if mv <= 1 or mv >= 2850: return ''
    r = RF * mv / (3300.0 - mv)
    return f'{1.0/(1.0/298.15 + math.log(r/10000.0)/3380.0) - 273.15:.2f}'
CMD = pathlib.Path('/tmp/peltier_cmd.txt'); CMD.write_text('')
out = pathlib.Path(__file__).parent / 'data' / f"live_{datetime.datetime.now():%Y-%m-%d_%H%M}.csv"
out.parent.mkdir(exist_ok=True)
port = glob.glob('/dev/cu.usbmodem*')[0]
s = serial.Serial(port, 115200, timeout=0.2)
t0 = time.time()
print('logging to', out, flush=True)
with open(out, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['t_s', 'clock', 'mV', 'ohm_fw', 'T_C_fw', 'T_C_corrected', 'event']); f.flush()
    s.write(b'o\n'); time.sleep(0.2); s.write(b'm500\n')
    while time.time() - t0 < dur:
        c = CMD.read_text().strip().splitlines() if CMD.exists() else []
        if c:
            CMD.write_text('')
            for line in c:
                s.write((line + '\n').encode())
                w.writerow([f'{time.time()-t0:.1f}', datetime.datetime.now().strftime('%H:%M:%S'), '', '', '', '', 'CMD ' + line]); f.flush()
        try: l = s.readline().decode(errors='ignore').strip()
        except Exception as e:
            w.writerow([f'{time.time()-t0:.1f}', '', '', '', '', '', f'LOST BOARD {e}']); f.flush(); break
        if not l: continue
        if l.startswith('T,'):
            p = l.split(',')
            try: w.writerow([f'{time.time()-t0:.1f}', datetime.datetime.now().strftime('%H:%M:%S'), p[2], p[3], p[4], tc(float(p[2])), '']); f.flush()
            except IndexError: pass
        else:
            w.writerow([f'{time.time()-t0:.1f}', datetime.datetime.now().strftime('%H:%M:%S'), '', '', '', '', 'BOARD ' + l]); f.flush()
    s.write(b'o\n')
