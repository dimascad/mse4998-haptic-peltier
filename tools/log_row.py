#!/usr/bin/env python3
"""Append one reading: log_row.py V I Thot Tcold [dir]. Refuses V>1.0; flags I>0.7 A."""
import sys, csv, time, pathlib
V_MAX, I_MAX = 1.0, 0.7
import os
p = pathlib.Path(__file__).parent / 'data' / os.environ.get('PELTIER_FILE', 'session_2026-11-04.csv')
v, i, th, tc = map(float, sys.argv[1:5])
d = sys.argv[5] if len(sys.argv) > 5 else 'a'
if v > V_MAX:
    sys.exit(f'REFUSED: {v} V > {V_MAX} V')
new = not p.exists()
t0 = p.stat().st_ctime if not new else time.time()
with open(p, 'a', newline='') as f:
    w = csv.writer(f)
    if new:
        w.writerow(['t_s', 'dir', 'V_V', 'I_A', 'P_W', 'R_ohm', 'T_hot_C', 'T_cold_C', 'dT_C'])
    w.writerow([os.environ.get('T_S') or f'{time.time() - t0:.0f}', d, v, i, f'{v*i:.3f}', f'{v/i:.3f}' if i else '', th, tc, f'{th-tc:.1f}'])
print(f'logged V={v} I={i} P={v*i:.2f} W R={v/i if i else float("nan"):.2f} ohm dT={th-tc:.1f} C')
if i > I_MAX:
    print('!!! I above 0.7 A: turn supply OFF')
