"""Script 1: synthetic end-to-end test of radar/dsp.py.

Builds fake 1 MSPS Pluto RX data (clutter tone + Doppler-shifted target + noise),
runs the full chain, and prints PASS/FAIL for each acceptance case.

Run from the repo root:  python -m scripts.test_dsp_sim
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")                      # save figures without opening a window
import matplotlib.pyplot as plt

from radar import config, dsp

FS_OUT = config.fs / config.decim          # 2 kSPS after decimation
SKIP = 20                                  # decimator start-up samples to discard
TOL_HZ = 0.3                               # acceptance tolerance on Doppler
FIG_DIR = "figures"

results = []                               # (name, passed) for the summary


def report(name, passed, detail):
    """Print one PASS/FAIL line and remember the result for the summary."""
    results.append((name, passed))
    print(f"[{'PASS' if passed else 'FAIL'}] {name:32s} {detail}")


# signal model
def make_signal(fd, duration=2.0, fs=config.fs, f_tone=config.f_tone,
                clutter_amp=1.0, target_amp=0.01, noise_db=-80.0, seed=0):
    """Synthetic RX baseband at fs: clutter at f_tone, target at f_tone + fd(t), noise.

    fd: constant Doppler in Hz, or a function fd(t) -> Hz (e.g. pendulum).
    noise_db: total complex noise power relative to a unit-amplitude tone.
    Returns a complex128 array of length duration * fs.
    """
    n = int(round(duration * fs))
    t = np.arange(n) / fs
    fd_t = fd(t) if callable(fd) else np.full(n, float(fd))

    # Instantaneous frequency must be integrated to get phase (needed when fd varies).
    phase_target = 2 * np.pi * np.cumsum(f_tone + fd_t) / fs
    clutter = clutter_amp * np.exp(1j * (2 * np.pi * f_tone * t + 0.7))  # arbitrary phase
    target = target_amp * np.exp(1j * phase_target)

    rng = np.random.default_rng(seed)
    sigma = np.sqrt(10 ** (noise_db / 10) / 2)                          # per I and Q
    noise = sigma * (rng.standard_normal(n) + 1j * rng.standard_normal(n))
    return clutter + target + noise


# the chain
def to_baseband(x):
    """mixdown -> decimate, discarding the filter start-up. Returns 2 kSPS samples."""
    y = dsp.decimate(dsp.mixdown(x, config.fs, config.f_tone))
    return y[SKIP:]


def run_chain(x, clutter_removal=True):
    """Full DSP chain on raw 1 MSPS samples. Returns (fd_hat_Hz, v_hat_mps)."""
    y = to_baseband(x)
    if clutter_removal:
        y = dsp.remove_clutter(y, "mean")
    mid = len(y) // 2                                  # one frame from the middle
    frame = y[mid - config.N_fft // 2: mid + config.N_fft // 2]
    f, P_db = dsp.spectrum_db(frame, FS_OUT)
    fd_hat = dsp.peak_freq(f, P_db)
    return fd_hat, dsp.doppler_to_velocity(fd_hat)


# test cases
def test_constant(fd, clutter_removal=True, label=None):
    """Target at a constant Doppler fd (Hz): pass if the estimate is within TOL_HZ."""
    fd_hat, v_hat = run_chain(make_signal(fd), clutter_removal)
    v_true = dsp.doppler_to_velocity(fd)
    err = fd_hat - fd
    label = label or f"fd = {fd:+.1f} Hz"
    report(label, abs(err) <= TOL_HZ,
           f"fd_hat = {fd_hat:+8.3f} Hz (err {err:+.3f}), "
           f"v_hat = {v_hat:+.4f} m/s (true {v_true:+.4f})")


def test_pendulum(amp_hz=15.0, f_swing=0.5, duration=4.0, tol_hz=0.5):
    """Swinging target (sinusoidal Doppler): track it frame by frame and save the spectrogram.

    Passes if every frame outside the guard band is within tol_hz of the truth.
    """
    def fd_func(t):
        """True Doppler (Hz) at time t: a sine of amplitude amp_hz at f_swing Hz."""
        return amp_hz * np.sin(2 * np.pi * f_swing * t)

    y = dsp.remove_clutter(to_baseband(make_signal(fd_func, duration=duration)), "mean")
    t_frames, f, S_db = dsp.spectrogram_db(y, FS_OUT)

    # Map frame-center time back to input time: add skipped samples, subtract filter delay.
    t_true = t_frames + SKIP / FS_OUT - dsp.group_delay_sec
    fd_true = fd_func(t_true)
    fd_hat = np.array([dsp.peak_freq(f, S_db[:, i]) for i in range(S_db.shape[1])])

    usable = np.abs(fd_true) > config.guard_hz         # guard band hides the rest
    err = np.abs(fd_hat - fd_true)[usable]
    report("pendulum micro-Doppler", err.max() <= tol_hz,
           f"max |err| = {err.max():.3f} Hz, median {np.median(err):.3f} Hz "
           f"over {usable.sum()}/{len(usable)} frames outside guard")

    os.makedirs(FIG_DIR, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 4))
    pcm = ax.pcolormesh(t_true, f, S_db, shading="nearest", vmin=-100, vmax=-30)
    ax.plot(t_true, fd_true, "w--", lw=1, label="true $f_d(t)$")
    ax.set_ylim(-40, 40)
    ax.set_xlabel("time (s)")
    ax.set_ylabel("Doppler (Hz)")
    ax.set_title("Synthetic pendulum: 15·sin(2π·0.5·t) Hz")
    ax.legend(loc="upper right")
    fig.colorbar(pcm, ax=ax, label="dB")
    path = os.path.join(FIG_DIR, "sim_pendulum_spectrogram.png")
    fig.savefig(path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print(f"       saved {path}")


def alias_freq(f_in, fs_out):
    """Where a tone at f_in lands after sampling at fs_out (in [-fs_out/2, fs_out/2))."""
    return (f_in + fs_out / 2) % fs_out - fs_out / 2


def test_decimator():
    """Single tones at the decimator INPUT (already mixed down). Measures output level.

    Pass band (|f| <= 400 Hz): gain within 0.5 dB of 0 dB.
    Stop band (aliases into the output band): at least 80 dB down.
    Transition band (400-1000 Hz): reported only, no pass/fail.
    """
    fs = config.fs
    t = np.arange(int(0.5 * fs)) / fs
    cases = [(0, "pass"), (300, "pass"), (900, "transition"),
             (1500, "stop"), (-100e3, "stop"), (-200e3, "stop")]
    for f_in, kind in cases:
        y = dsp.decimate(np.exp(2j * np.pi * f_in * t))[100:-100]   # steady state only
        gain_db = 20 * np.log10(np.sqrt(np.mean(np.abs(y) ** 2)) + 1e-300)
        where = f"-> {alias_freq(f_in, FS_OUT):+7.1f} Hz at output"
        name = f"decimator {f_in:+9.0f} Hz ({kind})"
        if kind == "pass":
            report(name, abs(gain_db) <= 0.5, f"gain {gain_db:+8.3f} dB {where}")
        elif kind == "stop":
            report(name, gain_db <= -80, f"gain {gain_db:+8.1f} dB {where}")
        else:
            print(f"[INFO] {name:32s} gain {gain_db:+8.1f} dB {where} (transition band)")


# main
if __name__ == "__main__":
    print(f"fs = {config.fs:.0f}, decim = {config.decim}, fs_out = {FS_OUT:.0f}, "
          f"nfft = {config.N_fft}, guard = {config.guard_hz} Hz, "
          f"group delay = {dsp.group_delay_sec * 1e3:.3f} ms\n")
    test_constant(+25.0)
    test_constant(-25.0)
    test_constant(+17.3)
    test_constant(+25.0, clutter_removal=False, label="fd = +25.0 Hz, no clutter removal")
    test_pendulum()
    test_decimator()

    n_fail = sum(not ok for _, ok in results)
    print(f"\n{len(results) - n_fail}/{len(results)} passed")
    sys.exit(1 if n_fail else 0)
