import marimo

__generated_with = "0.19.6"
app = marimo.App(width="medium", app_title="Peltier + thermistor bench panel")


@app.cell
def _():
    import csv
    import datetime
    import glob
    import math
    import statistics
    import threading
    import time
    from collections import deque
    from pathlib import Path

    import marimo as mo
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import serial

    return (Path, csv, datetime, deque, glob, math, mo, plt, serial, statistics, threading, time)


@app.cell
def _(Path):
    HERE = Path(__file__).resolve().parent
    LAB = HERE.parent  # labs/Lab03_Peltier
    ROOT = LAB.parent.parent  # MSE-4998-Research
    REF = LAB / "reference"
    GUIDE = LAB / "guide"
    DATA = LAB / "data"
    FW3 = LAB / "peltier_drive" / "src" / "main.cpp"
    FW2 = ROOT / "labs" / "Lab02_HBridge_ESP32" / "hbridge_toggle" / "src" / "main.cpp"
    return DATA, FW2, FW3, GUIDE, LAB, REF, ROOT


@app.cell
def _(mo):
    mo.md(
        """
        # Peltier + thermistor bench panel
        MSE 4998, Li Lab. Drives the Peltier through the H-bridge, shows the thermistor live, and keeps the
        wiring, photos and firmware in one place.

        **Before using:** close the VS Code serial monitor (only one program can hold the port),
        and keep the **DP100 at 0.3 V or less**, current limit 0.7 A. Upload new firmware only with the DP100 output **off**.
        """
    )
    return


@app.cell
def _(deque, glob, math, serial, threading, time):
    class SerialLink:
        """Background reader for the board. Thermistor lines look like T,<ms>,<mV>,<ohm>,<degC>."""

        def __init__(self):
            self.ser = None
            self.stop = threading.Event()
            self.samples = deque(maxlen=8000)  # (time, mV, ohm, degC)
            self.messages = deque(maxlen=40)
            self.status = "not connected"
            self.error = ""

        @staticmethod
        def ports():
            return sorted(glob.glob("/dev/cu.usbmodem*"))

        @property
        def connected(self):
            return self.ser is not None and self.ser.is_open

        def connect(self, port):
            self.disconnect()
            try:
                self.ser = serial.Serial(port, 115200, timeout=0.2)
            except Exception as e:
                self.ser = None
                self.error = f"could not open {port}: {e}"
                return
            self.error = ""
            self.stop.clear()
            threading.Thread(target=self._read, daemon=True).start()

        def _read(self):
            while not self.stop.is_set():
                try:
                    line = self.ser.readline().decode(errors="ignore").strip()
                except Exception as e:
                    if not self.stop.is_set():
                        self.error = f"lost the board: {e}"
                    break
                if not line:
                    continue
                if line.startswith("T,"):
                    p = line.split(",")
                    try:
                        self.samples.append((time.time(), float(p[2]), float(p[3]), float(p[4])))
                    except (ValueError, IndexError):
                        pass
                else:
                    self.messages.append(line)
                    if line.startswith("dir="):
                        self.status = line

        def send(self, cmd):
            if not self.connected:
                self.error = "not connected"
                return False
            try:
                self.ser.write((cmd + "\n").encode())
                return True
            except Exception as e:
                self.error = str(e)
                return False

        def disconnect(self):
            self.stop.set()
            if self.ser is not None:
                try:
                    self.ser.close()
                except Exception:
                    pass
            self.ser = None
            self.status = "not connected"

        def __del__(self):
            try:
                self.disconnect()
            except Exception:
                pass

    link = SerialLink()
    return SerialLink, link


@app.cell
def _(mo):
    mo.md("## 1. Connect")
    return


@app.cell
def _(mo):
    rescan = mo.ui.button(label="Rescan ports")
    return (rescan,)


@app.cell
def _(SerialLink, mo, rescan):
    rescan  # re-run when clicked
    _p = SerialLink.ports()
    port = mo.ui.dropdown(
        options=_p if _p else ["(no board found)"],
        value=_p[0] if _p else "(no board found)",
        label="Board port",
    )
    return (port,)


@app.cell
def _(link, mo, port):
    connect_btn = mo.ui.button(label="Connect", kind="success", on_click=lambda _: link.connect(port.value))
    disconnect_btn = mo.ui.button(label="Disconnect", on_click=lambda _: link.disconnect())
    mo.hstack([port, connect_btn, disconnect_btn], justify="start", gap=1)
    return connect_btn, disconnect_btn


@app.cell
def _(mo):
    mo.md("## 2. Drive the Peltier")
    return


@app.cell
def _(mo):
    safety = mo.ui.checkbox(
        label="DP100 is at 0.3 V or less (never above 1.0 V), current limit 0.7 A, and I am watching the hot face (stop at 70 C / 158 F)"
    )
    direction = mo.ui.radio(
        options={"direction a (GPIO 6)": "a", "direction b (GPIO 7, conducted on 11/4)": "b"},
        value="direction b (GPIO 7, conducted on 11/4)",
        label="Direction",
    )
    duty = mo.ui.slider(0, 100, step=5, value=100, label="Duty %", show_value=True)
    run_s = mo.ui.number(1, 120, step=1, value=30, label="Timed pulse (seconds, max 120)")
    rate = mo.ui.dropdown(
        options={"off": 0, "0.2 s": 200, "0.5 s": 500, "1 s": 1000},
        value="0.5 s",
        label="Thermistor readout every",
    )
    return direction, duty, rate, run_s, safety


@app.cell
def _(direction, duty, link, mo, rate, run_s, safety):
    def _ok():
        if not link.connected:
            link.error = "connect the board first"
            return False
        if not safety.value:
            link.error = "tick the safety box first"
            return False
        link.error = ""
        return True

    def _drive(_):
        if _ok():
            link.send(direction.value)
            link.send("t900")
            link.send(f"p{int(duty.value)}")

    def _timed(_):
        if _ok():
            link.send(direction.value)
            link.send(f"r{int(min(run_s.value, 120))}")

    drive_btn = mo.ui.button(label="Drive ON (uses duty)", kind="warn", on_click=_drive)
    timed_btn = mo.ui.button(label="Run timed pulse", kind="warn", on_click=_timed)
    stop_btn = mo.ui.button(label="STOP drive", kind="danger", on_click=lambda _: link.send("o"))
    status_btn = mo.ui.button(label="Ask status", on_click=lambda _: link.send("s"))
    rate_btn = mo.ui.button(label="Set readout rate", on_click=lambda _: link.send(f"m{int(rate.value)}"))
    mo.vstack(
        [
            safety,
            mo.hstack([direction, duty], justify="start", gap=2),
            mo.hstack([run_s, drive_btn, timed_btn, stop_btn, status_btn], justify="start", gap=1, align="end"),
            mo.hstack([rate, rate_btn], justify="start", gap=1, align="end"),
        ]
    )
    return drive_btn, rate_btn, status_btn, stop_btn, timed_btn


@app.cell
def _(mo):
    mo.md("## 3. Live thermistor")
    return


@app.cell
def _(mo):
    tick = mo.ui.refresh(options=["1s", "2s"], default_interval="1s", label="Live update")
    window = mo.ui.slider(10, 300, step=10, value=60, label="Plot window (s)", show_value=True)
    return tick, window


@app.cell
def _(link, math, mo, plt, statistics, tick, time, window):
    tick  # re-run on every refresh
    _now = time.time()
    _pts = [s for s in list(link.samples) if _now - s[0] <= window.value]
    _recent = [s[1] for s in _pts if _now - s[0] <= 10]
    if len(_recent) < 3:
        _kind, _msg = "neutral", "No thermistor data yet. Connect the board and let it run."
    else:
        _mean, _sd = statistics.mean(_recent), statistics.pstdev(_recent)
        if _mean > 2700:
            _kind, _msg = "danger", f"OPEN ({_mean:.0f} mV): the thermistor leg is not connected."
        elif _sd > 120:
            _kind, _msg = "warn", f"UNSTABLE (spread {_sd:.0f} mV): loose contact. Do not trust the temperature."
        elif 1400 <= _mean <= 1950 and _sd <= 25:
            _kind, _msg = "success", f"GOOD ({_mean:.0f} mV, steady): the divider is behaving."
        else:
            _kind, _msg = "warn", f"Steady at {_mean:.0f} mV but outside 1500 to 1900 mV: loaded divider, or not room temperature."
    _last = _pts[-1] if _pts else None
    _line = (
        f"Latest: {_last[1]:.0f} mV, {_last[2]:.0f} ohm, **{_last[3]:.1f} C**" if _last and not math.isnan(_last[3]) else "Latest: no valid reading"
    )
    _fig, (_a1, _a2) = plt.subplots(2, 1, figsize=(8, 4.6), sharex=True)
    if _pts:
        _t = [p[0] - _now for p in _pts]
        _a1.plot(_t, [p[3] for p in _pts], color="#EE7733", lw=1.4)
        _a2.plot(_t, [p[1] for p in _pts], color="#0077BB", lw=1.4)
    _a1.set_ylabel("Temperature (C)")
    _a1.set_ylim(-10, 100)
    _a2.set_ylabel("Divider (mV)")
    _a2.axhspan(1500, 1900, color="#117733", alpha=0.12)
    _a2.axhline(2900, color="gray", ls=":", lw=1)
    _a2.set_ylim(0, 3100)
    _a2.set_xlabel("seconds ago")
    for _ax in (_a1, _a2):
        _ax.grid(True, alpha=0.3)
        for _s in ("top", "right"):
            _ax.spines[_s].set_visible(False)
    _fig.tight_layout()
    _out = mo.vstack(
        [
            mo.hstack([tick, window], justify="start", gap=2),
            mo.callout(mo.md(_msg), kind=_kind),
            mo.md(_line),
            mo.md(f"Board: `{link.status}`" + (f"  \n**Note:** {link.error}" if link.error else "")),
            mo.as_html(_fig),
        ]
    )
    plt.close(_fig)
    _out
    return


@app.cell
def _(mo):
    mo.md("## 4. Log a reading (DP100 and FLIR by hand, thermistor automatic)")
    return


@app.cell
def _(mo):
    dp_v = mo.ui.number(0, 1.0, step=0.05, value=0.1, label="DP100 volts")
    dp_i = mo.ui.number(0, 1.0, step=0.001, value=0.0, label="DP100 amps")
    hot_f = mo.ui.number(0, 300, step=0.1, value=75.0, label="FLIR hot face (F)")
    cold_f = mo.ui.number(0, 300, step=0.1, value=75.0, label="FLIR cold face (F)")
    get_rows, set_rows = mo.state([])
    return cold_f, dp_i, dp_v, get_rows, hot_f, set_rows


@app.cell
def _(DATA, cold_f, csv, datetime, dp_i, dp_v, get_rows, hot_f, link, mo, set_rows, statistics, time):
    _file = DATA / f"dashboard_{datetime.date.today().isoformat()}.csv"

    def _log(_):
        _v, _i = dp_v.value, dp_i.value
        _hot, _cold = (hot_f.value - 32) * 5 / 9, (cold_f.value - 32) * 5 / 9
        _now = time.time()
        _recent = [s[3] for s in list(link.samples) if _now - s[0] <= 3 and s[3] == s[3]]
        _th = round(statistics.median(_recent), 2) if _recent else ""
        _row = {
            "time": datetime.datetime.now().strftime("%H:%M:%S"),
            "board": link.status,
            "V": _v,
            "I": _i,
            "P_W": round(_v * _i, 3),
            "R_ohm": round(_v / _i, 3) if _i else "",
            "hot_C": round(_hot, 1),
            "cold_C": round(_cold, 1),
            "dT_C": round(_hot - _cold, 1),
            "thermistor_C": _th,
        }
        _file.parent.mkdir(exist_ok=True)
        _new = not _file.exists()
        with open(_file, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(_row))
            if _new:
                w.writeheader()
            w.writerow(_row)
        set_rows(lambda r: r + [_row])

    log_btn = mo.ui.button(label="Log this reading", kind="success", on_click=_log)
    _warn = []
    if dp_v.value > 1.0:
        _warn.append("Voltage above 1.0 V: turn the supply down.")
    if dp_i.value > 0.7:
        _warn.append("Current above 0.7 A: turn the output OFF.")
    if hot_f.value > 158:
        _warn.append("Hot face above 70 C (158 F): turn the output OFF.")
    mo.vstack(
        [
            mo.hstack([dp_v, dp_i, hot_f, cold_f, log_btn], justify="start", gap=1, align="end"),
            *[mo.callout(w, kind="danger") for w in _warn],
            mo.md(f"Saved to `{_file.name}` in the data folder."),
            mo.ui.table(get_rows(), selection=None) if get_rows() else mo.md("_Nothing logged yet._"),
        ]
    )
    return (log_btn,)


@app.cell
def _(mo):
    mo.md("## 5. Reference")
    return


@app.cell
def _(DATA, REF, GUIDE, csv, mo, plt):
    def _img(path, caption):
        return mo.vstack([mo.image(src=str(path), width=760), mo.md(f"_{caption}_")]) if path.exists() else mo.md(f"_missing: {path.name}_")

    _rows = []
    _f = DATA / "session_2026-11-04.csv"
    if _f.exists():
        with open(_f) as fh:
            _rows = [r for r in csv.DictReader(fh) if r["T_cold_C"] not in ("nan", "")]
    _sweep = mo.md("_No 11/4 data file found._")
    if _rows:
        _fig, _ax = plt.subplots(figsize=(6.4, 3.4))
        _v = [float(r["V_V"]) for r in _rows]
        _ax.plot(_v, [float(r["T_hot_C"]) for r in _rows], "-o", color="#EE7733", label="Hot face")
        _ax.plot(_v, [float(r["T_cold_C"]) for r in _rows], "--s", color="#0077BB", label="Cold face")
        _ax.plot(_v, [float(r["dT_C"]) for r in _rows], ":^", color="#AA3377", label="dT")
        _ax.set_xlabel("Supply voltage (V)")
        _ax.set_ylabel("Temperature (C)")
        _ax.grid(True, alpha=0.3)
        _ax.legend(frameon=False)
        for _s in ("top", "right"):
            _ax.spines[_s].set_visible(False)
        _fig.tight_layout()
        _sweep = mo.vstack([mo.as_html(_fig), mo.md("_Peltier voltage sweep, 4 Nov 2026, direction b, hand-read from the FLIR._")])
        plt.close(_fig)

    mo.accordion(
        {
            "Every connection (numbered wires)": _img(REF / "everything_connected.png", "Wires 1 to 4 (thermistor) and 10 to 11 (Peltier leads) are new."),
            "Thermistor wiring": _img(REF / "thermistor_wiring.png", "3V3, 10 kOhm resistor, GPIO 0 node, thermistor, GND."),
            "Your board with the pads marked": _img(REF / "board_connections_on_photo.jpg", "GND, 3V3 and GPIO 0 pads on the DFRobot Beetle ESP32-C3."),
            "Beetle ESP32-C3 official pin diagram": _img(REF / "beetle_pin_diagram.png", "From the DFRobot wiki."),
            "Fluke lead placement": _img(GUIDE / "fluke_leads.png", "Where the meter leads go for each check."),
            "Fault decision chart": _img(GUIDE / "flowchart.png", "Each reading points to a cause."),
            "Voltage sweep (11/4)": _sweep,
        }
    )
    return


@app.cell
def _(FW2, FW3, mo):
    def _code(path):
        return mo.md(f"`{path.name}` in `{path.parent.parent.parent.name}`\n\n```cpp\n{path.read_text()}\n```") if path.exists() else mo.md("_file not found_")

    mo.vstack(
        [
            mo.md("## 6. Firmware"),
            mo.accordion(
                {
                    "Lab 2: H-bridge toggle with live f, d, p sweep commands": _code(FW2),
                    "Lab 3: Peltier drive with direction, timed run and thermistor readout": _code(FW3),
                }
            ),
        ]
    )
    return


@app.cell
def _(mo):
    mo.md(
        """
        ## 7. Known issues and next steps
        - **Thermistor reading is not trustworthy.** The part itself is fine (10.8 to 10.95 kOhm alone) but the thin wires and
          the resistor joints keep breaking. Live node voltage swings between 0 and 2.9 V. Re-solder with flux, pre-tinned
          tips, a fine tip at 330 to 350 C and strain relief, then expect **about 1.7 V and 22 to 24 C, steady**.
        - **Direction a showed 0 W at 0.1 V** on 4 Nov. Direction b conducts. Cause not found.
        - **No heatsink on the hot face**, so the cold face never went below room temperature.
        - **Still to do:** compare the thermistor with the FLIR at two temperatures, then the voltage and timed-run tests with logging.
        - **Safety:** never above 1.0 V, current limit 0.7 A, hot face under 70 C.
        """
    )
    return


if __name__ == "__main__":
    app.run()
