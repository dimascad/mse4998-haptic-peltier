# MSE 4998: haptic actuator and Peltier module

Li Flexible Biosensor Laboratory, Autumn 2026. Anthony DiMascio, Grace King, Ilker Keseroglu. Mentor: Chunyu Yang.

Firmware (C++, Arduino framework, PlatformIO) for a magnet-and-coil haptic actuator driven through an H-bridge, and for a Peltier module on the same bridge with a thermistor readout. Board: DFRobot Beetle ESP32-C3.

| Folder | Contents |
|---|---|
| `lab2_hbridge_toggle/` | H-bridge toggle with live `f`, `d`, `p` serial commands (frequency, duty rate, burst period) |
| `lab3_peltier_drive/` | Direct-current Peltier drive: `a`/`b` direction, `p` duty, `o` off, `t` idle shutoff, `r` timed run, `m` readout interval, `R`/`k` divider settings |
| `notebooks/` | Colab notebook with listings, instructions, the thermistor conversion and data plots |
| `tools/` | Python helpers: reading logger, live logger, Marimo bench panel |
| `data/` | Peltier voltage sweep and cool-down (4 Nov 2026); ESP32 divider-node voltage traces (2 Dec 2026) |
| `docs/` | Wiring diagrams, test card, fault guide, draft group report |

## Build and upload
1. Install VS Code and PlatformIO. Open `lab2_hbridge_toggle/` or `lab3_peltier_drive/`.
2. With the bridge supply **off** and only the laptop connected, click Upload. If it will not connect, hold BOOT, tap RESET, release BOOT.
3. Open the Serial Monitor at 115200 baud.

## Pins (USB-C up, left column: GND, 3V3, 0, 1, 4, 6, 5, 7)
GPIO 6: bridge gates, direction a. GPIO 7: direction b. GPIO 0: thermistor divider node (3V3, 10 kOhm resistor, GPIO 0, NTC thermistor, GND).

## Safety limits used
Bridge supply never above 1.0 V (0.3 V or less for the Peltier), current limit 0.7 A, Peltier hot face under 70 C.

## Status
The actuator study and the Peltier voltage sweep (to 0.3 V) are done. The thermistor was characterized (10.8 to 10.95 kOhm at room temperature); its in-circuit readout is not yet stable because of poor connections. The `R`/`k` firmware commands in `lab3_peltier_drive/` compile but were not flashed to the board.
