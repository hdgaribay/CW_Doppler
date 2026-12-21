"""Script 3, piece 2: over-the-air recording. TRANSMITS.

Sends the tone at config.fc + f_tone through the TX antenna, records
DURATION_S seconds on the RX antenna, and saves the samples (.npy) and the
settings (.json) to data/raw/ for offline processing (plot_capture.py).

Run: python -m scripts.capture
"""
import time, json
import numpy as np
from datetime import datetime
from pathlib import Path
from radar import config, pluto_io

DURATION_S = 10.0
DATA_DIR = Path("data/raw")


def record(sdr,duration_s = 10.0,rx_gain_db = 40,tx_atten_db = config.tx_atten_db):
    """Transmit the tone and capture duration_s of RX samples. Returns (x, settings)."""

    n_samples = int(duration_s * config.fs)
    settings = pluto_io.configure(sdr, rx_gain_db=rx_gain_db, tx_atten_db=tx_atten_db)
    try:
        pluto_io.start_tone(sdr)
        t0 = time.perf_counter()
        x = pluto_io.capture(sdr,n_samples)
        elapsed = time.perf_counter() - t0
    finally:
        pluto_io.stop_tx(sdr)
    settings.update({"duration_s" : duration_s, 
                     "num_samples": n_samples,
                    "f_tone": config.f_tone,
                    "elapsed_s" : elapsed})
    return x, settings


def save(x, settings, label):
    """Save x as .npy (complex64) and settings as .json in data/raw. Returns the base path."""
    DATA_DIR.mkdir(exist_ok=True,parents=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = DATA_DIR / f"capture_{label}_{stamp}"
    np.save(base.with_suffix(".npy"),x.astype(np.complex64))
    settings.update({"label": label, "timestamp" : stamp})
    base.with_suffix(".json").write_text(json.dumps(settings,indent = 2))
    return base

def rms_dbfs(x):
    """RMS level of x in dBFS."""
    rms = np.sqrt(np.mean(np.abs(x) ** 2))
    return 20 * np.log10(rms/config.adc_full_scale)

def main():
    """Record one labelled take, save it, and print checks (timing, level, peak, TX off)."""
    sdr = pluto_io.connect()
    label = input("Label (no dots, e.g. wave50cm): ").strip() or "test"
    print("Laptop Wi-Fi/BT off?") 
    input("Press Enter to start transmitting...")
    x, settings = record(sdr,duration_s= DURATION_S)
    base = save(x,settings,label)
    print(f"Saved {base}")
    print(f"Capture took {settings['elapsed_s']:.2f} s for {DURATION_S} s of data")
    peak = max(np.abs(x.real).max(), np.abs(x.imag).max())
    x_off = pluto_io.capture(sdr, 100_000)
    x_rms_dbfs = rms_dbfs(x)
    x_off_rms_dbfs = rms_dbfs(x_off)
    print(f"RMS amplitude (dBFS): {x_rms_dbfs:.1f}", f"Peak value for I and Q: {peak}")
    print(f"after TX off:  {x_off_rms_dbfs:.1f}")


if __name__ == "__main__":
    main()