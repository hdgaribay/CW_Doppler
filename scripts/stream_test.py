import time
import numpy as np
from radar import config,pluto_io

WORK_LOADS = [0.0, 0.03, 0.05, 0.06, 0.07, 0.10]
N_CALLS = 153

def time_rx_calls(sdr, n_calls, work_s=0.0):
    """Call sdr.rx() n_calls times; return (per-call durations in s, total wall time in s).

    work_s simulates processing after each call (like Script 6 will do).
    """

    durations = []
    t_start = time.perf_counter()
    for _ in range (n_calls):
        t0 = time.perf_counter()
        sdr.rx()
        durations.append(time.perf_counter()-t0)
        if work_s > 0:
            time.sleep(work_s)
    total_time = time.perf_counter() - t_start
    return np.array(durations), total_time


def summarize(durations, total_s, work_s, buffer_size=config.rx_buffer_size, fs=config.fs):
    """Turn rx() timings into keep-up numbers. Returns a dict (times in s)."""

    # How long Pluto takes to completely fill one buffer with samples
    t_buf = buffer_size / fs

    # How many times we called sdr.rx() (how many buffers we collected)
    n = len(durations)

    # How long Pluto should take to produce all n buffers
    expected_s = n * t_buf

    # Estimate the extra time spent setting things up during the first rx() call
    startup_s = durations[0] - t_buf

    # Ignore the first call because it includes startup overhead
    steady = durations[1:]

    # Average time spent inside each rx() call after startup
    mean_call_s = steady.mean()

    # Shortest time spent inside an rx() call after startup
    min_call_s = steady.min()

    # Count how many rx() calls took less than 10% of the buffer fill time
    # A very fast call suggests a full buffer was already waiting in the queue
    n_fast = int(np.sum(steady < 0.1 * t_buf))

    # Calculate how far behind schedule we are
    # Subtract the expected acquisition time, startup overhead,
    # and the final processing delay after the last buffer was received
    excess_s = total_s - expected_s - startup_s - work_s

    # Estimate how many extra samples Pluto produced while we fell behind
    # Some may still be queued, while others may have been dropped
    # max(0, ...) prevents us from reporting negative sample loss
    lost_max = max(0, round(excess_s * fs))

    # If we are less than one buffer behind schedule,
    # consider our computer fast enough to keep up
    keeping_up = bool(excess_s < t_buf)

    # Store all our measurements in a dictionary for easy access later
    return {
        "work_s": work_s,            
        "t_buf": t_buf,              
        "startup_s": startup_s,      
        "mean_call_s": mean_call_s,  
        "min_call_s": min_call_s,    
        "n_fast": n_fast,            
        "excess_s": excess_s,        
        "lost_max": lost_max,        
        "keeping_up": keeping_up     
    }


def main():
    """Time 10 s of rx() calls at each work load and print one row per load."""

    # Connect our computer to the PlutoSDR
    sdr = pluto_io.connect()

    # Configure Pluto's settings and manually set the receiver gain to 40 dB
    pluto_io.configure(sdr, rx_gain_db=40)

    # Calculate how long Pluto takes to fill one buffer with samples
    t_buf = config.rx_buffer_size / config.fs

    # Display the buffer size and how long it takes to fill in milliseconds
    print(f"Buffer: {config.rx_buffer_size} samples = {t_buf * 1e3:.1f} ms per rx()")

    # Create an empty list to store the results of each experiment
    rows = []

    # Print the column names for our results table
    print(f"{'work':>6} {'startup':>8} {'mean':>7} {'min':>7} "
          f"{'fast':>5} {'excess':>8} {'lost':>9} keeping up")

    # Repeat the experiment with different simulated processing delays
    for work_s in WORK_LOADS:

        # Destroy the previous receive buffer so we start each experiment fresh
        # This prevents old samples from the previous test affecting this one
        sdr.rx_destroy_buffer()

        # Receive N_CALLS buffers and measure how long each rx() call takes
        # Simulate processing by waiting work_s seconds after each receive
        durations, total_s = time_rx_calls(sdr, N_CALLS, work_s)

        # Analyze our measurements to determine if we're keeping up with Pluto
        r = summarize(durations, total_s, work_s)

        # Save this experiment's results for later use
        rows.append(r)

        # If we're falling behind, display the estimated potential sample loss
        if not r["keeping_up"]:
            lost = r["lost_max"]

        # Otherwise, report zero estimated losses
        else:
            lost = 0

        # Print the results of this experiment as one row in our table
        # Multiply seconds by 1000 (1e3) to convert them to milliseconds
        print(f"{r['work_s']*1e3:5.0f}ms "
              f"{r['startup_s']*1e3:6.0f}ms "
              f"{r['mean_call_s']*1e3:5.1f}ms "
              f"{r['min_call_s']*1e3:5.1f}ms "
              f"{r['n_fast']:5d} "
              f"{r['excess_s']:+7.3f}s "
              f"{lost:9d} "
              f"{r['keeping_up']}")


if __name__ == "__main__":
    main()