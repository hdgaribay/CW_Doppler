"""Script 7: radar speed vs. an independent video measurement (offline, no Pluto).

Three takes of a corner reflector on a pendulum, recorded with scripts/capture.py
and filmed from below at the same time. The reflector's back corner was tracked by
hand in Tracker (data/reference/pend*.txt). Prints bias and RMSE for each take and
saves figures/validation.png.

The radar speed comes from LiveProcessor, the same code the live radar runs.

Run: python -m scripts.validate
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import savgol_filter

from radar import dsp
from scripts.live_radar import LiveProcessor
from scripts.plot_capture import load

# (label, radar recording, Tracker export)
TAKES = [
    ("pendulum2", "data/raw/capture_pendulum2_20261227_170333", "data/reference/pend2.txt"),
    ("pendulum3", "data/raw/capture_pendulum3_20261227_170651", "data/reference/pend3.txt"),
    ("pendulum4", "data/raw/capture_pendulum4_20261227_170745", "data/reference/pend4.txt"),
]
PX_PER_M = 1800                     # video scale at the corner's height (+-2 %), from scale.mov
SHIFTS_S = np.arange(0, 8, 0.01)    # clock shifts to try
MIN_OVERLAP = 0.5                   # a shift must compare at least half of the detections
BIAS_LIMIT = 0.05                   # success criteria from README.md (m/s)
RMSE_LIMIT = 0.10
FIGURE = Path("figures/validation.png")
RESULTS = Path("data/reference/validation_results.json")


def load_track(path):
    """Read a Tracker export. Returns (t, y): time in s and position in pixels, clicked frames only."""
    data = np.genfromtxt(path, delimiter="\t", skip_header=2, usecols=(0, 1, 2))
    clicked = ~np.isnan(data[:, 2])
    return data[clicked, 0], data[clicked, 2]


def video_velocity(t, y, window=9, order=3):
    """Speed of the corner in m/s (toward the Pluto = +), smoothed; each stretch between gaps separately."""
    step = np.median(np.diff(t))
    starts = np.flatnonzero(np.diff(t) > 1.5 * step) + 1
    v = np.full(len(t), np.nan)
    for idx in np.split(np.arange(len(t)), starts):
        if len(idx) < window:
            continue
        dt = (t[idx[-1]] - t[idx[0]]) / (len(idx) - 1)
        v[idx] = savgol_filter(y[idx], window, order, deriv=1, delta=dt) / PX_PER_M
    return v


def radar_velocity(base):
    """Radar speed for one capture. Returns (t, v): time in s, m/s (approaching +), NaN = no target."""
    x, settings = load(base)
    rows = LiveProcessor(settings["rx_lo"]).process(x)
    t = np.array([row[0] for row in rows]) - dsp.group_delay_sec
    v = np.array([row[2] for row in rows])
    return t, v


def matched_speeds(shift, t_radar, v_radar, t_video, v_video):
    """Radar and video speed (m/s) at each radar detection, for one clock shift in s.

    shift: how much later an event happens on the radar's clock than in the video.
    Moments outside the video, or in a gap in it, are left out.
    Returns (radar, video), two arrays of the same length.
    """
    found = ~np.isnan(v_radar)
    t = t_radar[found] - shift
    v = v_radar[found]

    # Number of the video point just after each radar time, and the spacing around it
    k = np.clip(np.searchsorted(t_video, t), 1, len(t_video) - 1)
    spacing = t_video[k] - t_video[k - 1]
    step = np.median(np.diff(t_video))

    reference = np.interp(t, t_video, v_video)
    ok = ((t >= t_video[0]) & (t <= t_video[-1])
          & (spacing < 1.5 * step) & ~np.isnan(reference))
    return v[ok], reference[ok]


def rmse(radar, video):
    """Root-mean-square difference between radar and video speed (m/s)."""
    return np.sqrt(np.mean((radar - video) ** 2))


def find_shift(t_radar, v_radar, t_video, v_video):
    """Clock shift (s) that gives the smallest RMSE.

    This is the only value fitted to the data. Shifts that compare fewer than
    MIN_OVERLAP of the detections are skipped, so a few lucky points cannot win.
    """
    needed = MIN_OVERLAP * np.sum(~np.isnan(v_radar))
    best_shift, best_rmse = None, np.inf
    for shift in SHIFTS_S:
        radar, video = matched_speeds(shift, t_radar, v_radar, t_video, v_video)
        if len(radar) < needed:
            continue
        error = rmse(radar, video)
        if error < best_rmse:
            best_shift, best_rmse = float(shift), error
    if best_shift is None:
        raise ValueError("no clock shift gives enough overlap between radar and video")
    return best_shift


def summarize(radar, video):
    """Error statistics of matched speeds (m/s). Returns a dict.

    speed_ratio is the radar's speed as a fraction of the video's (best straight
    line through zero). Bias alone can hide a radar that reads too slow, because
    errors on approaching and receding swings cancel.
    """
    error = radar - video
    return {
        "n": len(error),
        "bias": float(np.mean(error)),
        "rmse": float(rmse(radar, video)),
        "median_abs": float(np.median(np.abs(error))),
        "speed_ratio": float(np.sum(radar * video) / np.sum(video ** 2)),
    }


def plot_results(takes, radar, video, total):
    """Save the figure: speed over time for each take, and radar vs. video for all points."""
    blue, orange, ink, grey, grid = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")

    for ax, take in zip(axes.flat, takes):
        t_video, v_video = take["t_video"], take["v_video"].copy()
        # Break the line where the corner was hidden, instead of drawing across the gap
        gaps = np.flatnonzero(np.diff(t_video) > 1.5 * np.median(np.diff(t_video))) + 1
        ax.plot(np.insert(t_video, gaps, np.nan), np.insert(v_video, gaps, np.nan),
                color=blue, linewidth=2, label="Video")
        ax.plot(take["t_radar"] - take["shift"], take["v_radar"], "o", color=orange,
                markersize=5, markeredgecolor="white", markeredgewidth=0.6, label="Radar")
        ax.set_xlim(0, 8)
        ax.set_ylim(-1.4, 1.4)
        ax.set_xlabel("Time in the video clip (s)")
        ax.set_ylabel("Speed toward the radar (m/s)")
        ax.set_title(f"{take['label']}: RMSE {take['stats']['rmse']:.2f} m/s", color=ink)
        ax.legend(loc="upper right", frameon=False, labelcolor=grey)

    ax = axes[1, 1]
    line = np.array([-1.4, 1.4])
    ax.fill_between(line, line - RMSE_LIMIT, line + RMSE_LIMIT, color=grid,
                    label=f"within {RMSE_LIMIT:.1f} m/s")
    ax.plot(line, line, color=grey, linewidth=1, label="perfect agreement")
    ax.plot(video, radar, "o", color=orange, markersize=5,
            markeredgecolor="white", markeredgewidth=0.6, label="one radar reading")
    ax.set_xlim(line)
    ax.set_ylim(line)
    ax.set_aspect("equal")
    ax.set_xlabel("Video speed (m/s)")
    ax.set_ylabel("Radar speed (m/s)")
    ax.set_title(f"All takes: RMSE {total['rmse']:.2f} m/s, {total['n']} readings", color=ink)
    ax.legend(loc="upper left", frameon=False, labelcolor=grey)

    for ax in axes.flat:
        ax.grid(color=grid, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=grey)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color(grid)

    FIGURE.parent.mkdir(exist_ok=True)
    fig.savefig(FIGURE, dpi=150)
    plt.close(fig)


def print_row(label, shift, stats):
    """Print one line of the results table."""
    print(f"{label:<10} {shift:>6} {stats['n']:>5} {stats['bias']:>+8.3f} {stats['rmse']:>8.3f} "
          f"{stats['median_abs']:>8.3f} {stats['speed_ratio']:>8.2f}")


def main():
    """Compare every take, print the results table, and save the figure and the numbers."""
    print(f"{'take':<10} {'shift':>6} {'n':>5} {'bias':>8} {'rmse':>8} {'median':>8} {'ratio':>8}")
    takes, all_radar, all_video = [], [], []
    for label, recording, track in TAKES:
        t_radar, v_radar = radar_velocity(recording)
        t_video, y = load_track(track)
        v_video = video_velocity(t_video, y)

        shift = find_shift(t_radar, v_radar, t_video, v_video)
        radar, video = matched_speeds(shift, t_radar, v_radar, t_video, v_video)
        stats = summarize(radar, video)
        print_row(label, f"{shift:.2f}", stats)

        all_radar.append(radar)
        all_video.append(video)
        takes.append({"label": label, "shift": shift, "stats": stats,
                      "t_radar": t_radar, "v_radar": v_radar,
                      "t_video": t_video, "v_video": v_video})

    radar, video = np.concatenate(all_radar), np.concatenate(all_video)
    total = summarize(radar, video)
    print_row("all", "", total)

    print(f"\nBias under {BIAS_LIMIT} m/s: {'PASS' if abs(total['bias']) < BIAS_LIMIT else 'FAIL'}")
    print(f"RMSE under {RMSE_LIMIT} m/s: {'PASS' if total['rmse'] < RMSE_LIMIT else 'FAIL'}")

    plot_results(takes, radar, video, total)
    results = {take["label"]: {"shift_s": take["shift"], **take["stats"]} for take in takes}
    results["all"] = total
    RESULTS.write_text(json.dumps(results, indent=2))
    print(f"\nSaved {FIGURE} and {RESULTS}")


if __name__ == "__main__":
    main()
