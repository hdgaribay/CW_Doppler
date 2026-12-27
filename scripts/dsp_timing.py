import time
import numpy as np
from radar import config,dsp

"""offline timing of the DSP chain per RX buffer (no Pluto)."""

BUF = config.rx_buffer_size
REPEATS = 50

def time_it(func, *args, repeats=REPEATS):

    # Create an empty list to store execution times
    times = []

    # Run the function multiple times for a more reliable measurement
    for _ in range(repeats):

        # Start the stopwatch
        t0 = time.perf_counter()

        # Execute the function using the provided inputs
        func(*args)

        # Stop the stopwatch and save the elapsed time
        times.append(time.perf_counter() - t0)

    # Convert the list into a NumPy array and seconds into milliseconds
    times = np.array(times) * 1e3

    # Return the typical execution time and worst observed execution time
    return np.median(times), times.max()

def main():
    """Time each DSP step on one RX buffer and compare the total with the budget."""
    # One RX buffer of test data. Content does not matter for timing;
    # size and type do (complex128, like capture() returns).
    rng = np.random.default_rng(0)
    x = 100 * (rng.standard_normal(BUF) + 1j * rng.standard_normal(BUF))

    # One 512-sample frame at 2 kSPS for the spectrum steps
    fs_out = config.fs / config.decim
    frame = x[:config.N_fft]
    f, P_db = dsp.spectrum_db(frame, fs_out)

    # (name, function, arguments) for each step Script 6 runs per buffer
    steps = [
        ("mixdown", dsp.mixdown, (x, config.fs, config.f_tone)),
        ("decimate", dsp.decimate, (x,)),
        ("spectrum_db", dsp.spectrum_db, (frame, fs_out)),
        ("peak_freq", dsp.peak_freq, (f, P_db)),
    ]

    print(f"One buffer = {BUF} samples = {BUF / config.fs * 1e3:.1f} ms of signal; "
          f"{REPEATS} repeats per step")
    print(f"{'step':12s} {'median':>9s}  {'max':>10s}")
    results = {}
    for name, func, args in steps:
        med, worst = time_it(func, *args)
        results[name] = med
        print(f"{name:12s} {med:7.2f} ms  (max {worst:6.2f})")

    # Spectra per buffer: 131 new samples at 2 kSPS, one spectrum every hop
    frames_per_buf = BUF / config.decim / config.hop
    total = (results["mixdown"] + results["decimate"]
             + frames_per_buf * (results["spectrum_db"] + results["peak_freq"]))

    budget_ms = 49      # 65.5 ms buffer period - ~16.5 ms USB transfer (Script 4)
    print(f"\nSpectra per buffer: {frames_per_buf:.2f}")
    print(f"Total per buffer: {total:.1f} ms = {100 * total / budget_ms:.0f}% "
          f"of the {budget_ms} ms budget")

if __name__ == "__main__":
    main()
