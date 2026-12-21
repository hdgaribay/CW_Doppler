"""Script 3, piece 3: process a saved recording offline (no Pluto needed).

Loads a capture from data/raw/, mixes the tone to 0 Hz, decimates to 2 kSPS,
removes clutter, and plots the spectrogram (top) with the detected velocity
(bottom). Saves the figure to figures/.

Run: python -m scripts.plot_capture [data/raw/capture_<label>_<stamp>]
     (no argument = the newest capture)
"""
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from scipy.constants import c
from radar import config, dsp


def load(base):
    """Load a capture saved by capture.save(). base = path without extension. Returns (x, settings)."""
    x = np.load(Path(base).with_suffix(".npy")).astype(np.complex128)
    settings = json.loads(Path(base).with_suffix(".json").read_text())
    return x, settings


def to_baseband(x, settings):
    """Turn raw 1 MSPS samples into 2 kSPS Doppler baseband. Returns (y, fs_out).

    Mixes the tone to 0 Hz, decimates, drops the filter start-up and tail
    (SKIP samples at each end), and removes the stationary clutter.
    The sample rate and tone come from the file's settings, not from config.
    """
    SKIP = 20
    fs = settings["sample_rate"]
    f_tone = settings["f_tone"]
    y = dsp.mixdown(x, fs, f_tone)
    y = dsp.decimate(y)
    y = y[SKIP:-SKIP]
    fs_out = fs / config.decim
    y = dsp.remove_clutter(y, "mean")
    return y, fs_out


def plot_results(y, fs_out, settings, out_path=None):
    """Spectrogram (top) and detected radial velocity (bottom) on a shared time axis."""
    # Compute once; both panels use the same frames
    t, f, S_db = dsp.spectrogram_db(y, fs_out)
    v = velocity_track(f, S_db, settings["rx_lo"])

    k = 2 * settings["rx_lo"] / c            # Doppler Hz per m/s (2 / wavelength)
    f_lim = 100                              # Hz shown on the spectrogram

    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(10, 7),
                                   layout="constrained")

    # Top: spectrogram, 60 dB display range below the strongest value
    vmax = S_db.max()
    mesh = ax1.pcolormesh(t, f, S_db, shading="nearest",
                          vmin=vmax - 60, vmax=vmax)
    ax1.set_ylim(-f_lim, f_lim)
    ax1.set_ylabel("Doppler (Hz)")
    ax1.set_title(settings["label"])
    secax = ax1.secondary_yaxis("right", functions=(lambda f: f / k,
                                                    lambda v: v * k))
    secax.set_ylabel("Velocity (m/s)")

    # One color bar for both panels keeps their widths equal
    fig.colorbar(mesh, ax=[ax1, ax2], label="dB re 1 count")

    # Bottom: one dot per detected frame; NaN (no target) leaves a gap
    n_det = np.sum(~np.isnan(v))
    ax2.plot(t, v, ".", markersize=3)
    ax2.axhline(0, color="gray", linewidth=0.5)
    ax2.set_ylim(-f_lim / k, f_lim / k)      # same range as the top panel's right axis
    ax2.set_xlabel("Time (s)")
    ax2.set_ylabel("Velocity (m/s)")
    ax2.set_title(f"Strongest target per frame ({n_det} of {len(v)} frames detected)",
                  fontsize=10)
    ax2.grid(True, alpha=0.3)

    if out_path:
        fig.savefig(out_path, dpi=150)
    plt.show()


def velocity_track(f, S_db, fc, threshold_db=15.0, f_max=150.0):
    """Radial velocity (m/s, approaching +) of the strongest target in each spectrogram frame.

    Searches within ±f_max Hz. A frame counts as a detection only if its peak
    is at least threshold_db above the frame's median (its noise level);
    otherwise its value is NaN ("no target", not 0 m/s).
    """
    band =np.abs(f) <= f_max
    fb = f[band]
    v = np.full(S_db.shape[1], np.nan)
    for i in range(S_db.shape[1]):
        col = S_db[band, i]
        f_d = dsp.peak_freq(fb, col)
        level = col[np.argmin(np.abs(fb - f_d))]
        noise = np.median(col)
        if level - noise >= threshold_db:
            v[i] = dsp.doppler_to_velocity(f_d, fc)
    return v




def main():
    """Process the capture named on the command line (or the newest one) and save its figure."""
    if len(sys.argv) > 1:
        base = Path(sys.argv[1])
    else:
        base = max(Path("data/raw").glob("capture_*.npy"), key = lambda p: p.stat().st_mtime).with_suffix("")
    x,settings = load(base)
    y,fs_out = to_baseband(x,settings)
    Path("figures").mkdir(exist_ok=True)
    out = Path("figures") / f"{base.name}_results.png"
    plot_results(y, fs_out, settings, out) 
    print(f"Saved {out}")


if __name__ == "__main__":
    main()