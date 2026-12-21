import json
import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from scipy.constants import c
from radar import config, dsp


def load(base):
    x = np.load(Path(base).with_suffix(".npy")).astype(np.complex128)
    settings = json.loads(Path(base).with_suffix(".json").read_text())
    return x, settings


def to_baseband(x, settings):
    SKIP = 20
    fs = settings["sample_rate"]
    f_tone = settings["f_tone"]
    y = dsp.mixdown(x, fs, f_tone)
    y = dsp.decimate(y)
    y = y[SKIP:-SKIP]
    fs_out = fs / config.decim
    y = dsp.remove_clutter(y, "mean")
    return y, fs_out


def plot_spectrogram(y, fs_out, settings, out_path = None):
    t, f, S_db = dsp.spectrogram_db(y,fs_out)
    fig, ax = plt.subplots(figsize = (10,5))
    vmax = S_db.max()
    mesh = ax.pcolormesh(t,f,S_db,shading = "nearest",vmin = vmax-60,vmax=vmax)
    ax.set_ylim(-100, 100)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Doppler (Hz)")
    ax.set_title(settings["label"])
    fig.colorbar(mesh, ax=ax, label="dB re 1 count", pad=0.12)
    k = 2 * settings["rx_lo"] / c
    ax.secondary_yaxis("right", functions=(lambda f: f / k, lambda v: v * k)).set_ylabel("Velocity (m/s)")
    if out_path: 
        fig.savefig(out_path, dpi=150)
    plt.show()


def main():
    if len(sys.argv) > 1: 
        base = Path(sys.argv[1])
    else:
        base = max(Path("data/raw").glob("capture_*.npy"), key = lambda p: p.stat().st_mtime).with_suffix("")
    x,settings = load(base)
    y,fs_out = to_baseband(x,settings)
    Path("figures").mkdir(exist_ok=True)
    out = Path("figures") / f"{base.name}_spectrogram.png"
    plot_spectrogram(y, fs_out, settings, out) 
    print(f"Saved {out}")


if __name__ == "__main__":
    main()