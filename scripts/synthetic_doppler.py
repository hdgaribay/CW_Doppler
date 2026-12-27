import numpy as np
from scipy.constants import c
from radar import config,pluto_io,dsp
from scripts.plot_capture import to_baseband,velocity_track

TX_N = 200000
DELTAS_HZ = [0, 5, -5, 25, -25, 100, -100]

def measure_delta(sdr, delta_hz, duration_s = 2.0, rx_gain_db = 30):
    """Transmit the tone at f_tone + delta_hz, capture duration_s of RX, always stop TX.

    Returns (x, settings). settings["f_tone"] stays the RX mixdown frequency
    (config.f_tone); the offset is stored separately as "delta_hz".
    """
    n_samples = int(duration_s * config.fs)
    settings = pluto_io.configure(sdr,rx_gain_db=rx_gain_db)
    try:
        pluto_io.start_tone(sdr, f_tone=config.f_tone + delta_hz, n_samples=TX_N)
        x = pluto_io.capture(sdr,n_samples)
    finally:
        pluto_io.stop_tx(sdr)
    settings.update({"f_tone": config.f_tone, 
                     "delta_hz": delta_hz, 
                     "tx_freq_hz": config.f_tone + delta_hz, 
                     "duration_s": duration_s})
    return x, settings


def estimate(x,settings):
    """Run the radar chain on one capture and compare with the true offset. Returns a dict."""

    y,fs_out = to_baseband(x,settings)
    t,f,S_db = dsp.spectrogram_db(y,fs_out)
    v = velocity_track(f,S_db,settings["rx_lo"])
    det = v[~np.isnan(v)]
    k = 2 * settings["rx_lo"]/c
    delta = settings["delta_hz"]
    result = {"delta_hz": delta, "n_frames" : len(v), "n_det": len(det), "v_true": delta/k}
    if len(det) == 0:
        result.update({"fd_med": np.nan, "bias_hz": np.nan, "std_hz": np.nan, "v_med": np.nan})
    else:
        fd = det * k
        result.update({"fd_med": np.median(fd), "bias_hz": np.median(fd) - delta, "std_hz": fd.std(), "v_med": np.median(det)})
    return result


def main():
    input("SMA cable TX->RX, antennas OFF? Press Enter to transmit...")
    sdr = pluto_io.connect()
    print(f"{'delta':>6} {'found':>8} {'f_d':>9} {'bias':>8} {'std':>8} {'v':>8} {'v_true':>8}")
    for delta_hz in DELTAS_HZ:
        x, settings = measure_delta(sdr, delta_hz)
        r = estimate(x, settings)
        found = f"{r['n_det']}/{r['n_frames']}"
        print(f"{r['delta_hz']:+6d} {found:>8} {r['fd_med']:+9.3f} {r['bias_hz']:+8.3f} {r['std_hz']:8.4f} {r['v_med']:+8.3f} {r['v_true']:+8.3f}")

if __name__ == "__main__":
    main()