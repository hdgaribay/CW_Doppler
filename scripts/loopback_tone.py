"""Script 2, step 2: TX-to-RX loopback over an SMA cable. TRANSMITS.

Sends the 100 kHz tone into the receiver through a cable and measures what
the radio does to a known signal: tone level, DC spike, IQ image, 3rd
harmonic, noise, and gain linearity across RX gains (gain_sweep).

Run: python -m scripts.loopback_tone
"""
from radar import config, pluto_io,dsp
import numpy as np
import json
from datetime import datetime
from pathlib import Path

DATA_DIR = Path("data/raw")

def acquire(sdr,rx_gain_db=0, tx_atten_db=config.tx_atten_db, amplitude=0.5, n_samples=2**18):
    """Transmit the loopback tone, capture it, and always stop TX.

    The only function in this script that transmits.
    Returns (samples, settings): raw IQ in ADC counts, and the read-back
    device settings plus the tone parameters used.
    """

    settings = pluto_io.configure(sdr, rx_gain_db=rx_gain_db, tx_atten_db=tx_atten_db)
    try:
        pluto_io.start_tone(sdr,amplitude=amplitude)
        samples = pluto_io.capture(sdr,n_samples=n_samples)
    finally:
        pluto_io.stop_tx(sdr)
    settings.update({"amplitude": amplitude, "num_samples": n_samples, "f_tone": config.f_tone})
    return samples, settings


def level_near(f,P_db,f_target,half_width_hz = 100):
    """Highest level (dB) in the spectrum within ±half_width_hz of f_target.

    Used to read the tone, DC, image and harmonic levels without needing them
    to sit exactly on a bin.
    """
    mask = np.abs(f-f_target) <= half_width_hz
    if not mask.any():
        raise ValueError(f"no bins within {half_width_hz} Hz of f_target={f_target} Hz")
    return np.max(P_db[mask])


def analyze(x,fs,f_tone,nfft = 50_000):
    """Measure the loopback spectrum. Pure function: no device access.

    Returns a dict: tone_hz, tone_dbfs, dc_dbc, image_dbc, spur3_dbc,
    noise_dbfs (median, per bin), plus f and P_db for plotting.
    """
    if len(x) < nfft:
        raise ValueError(f"need at least {nfft} samples, got {len(x)}")
    f,P_db = dsp.spectrum_db(x[:nfft]/config.adc_full_scale,fs,nfft)

    tone_dbfs = level_near(f,P_db,f_tone)

    # dBc = level relative to the tone. Both are in dB, so subtract.
    return {
        "tone_hz": dsp.peak_freq(f, P_db),      # strongest peak in the WHOLE band
        "tone_dbfs": tone_dbfs,
        "dc_dbc": level_near(f, P_db, 0) - tone_dbfs,
        "image_dbc": level_near(f, P_db, -f_tone) - tone_dbfs,
        "spur3_dbc": level_near(f, P_db, -3 * f_tone) - tone_dbfs,
        "noise_dbfs": np.median(P_db),          # median ignores the few strong peaks
        "f": f,
        "P_db": P_db,
    }

def gain_sweep(sdr, gains_db):
    """Acquire and analyze the loopback tone at each RX gain (transmits).

    Returns a list of dicts, one per gain.
    """
    rows = []
    for gain in gains_db:
        x, settings = acquire(sdr, rx_gain_db=gain)     # TX stays at its defaults

        # Use the END of the capture: the chip's I/Q correction is still
        # settling at the start.
        result = analyze(x[-50_000:], settings["sample_rate"], settings["f_tone"])

        rows.append({
            "rx_gain_db": settings["rx_gain_db"],       # what the device applied
            "tone_dbfs": result["tone_dbfs"],
            "image_dbc": result["image_dbc"],
            "spur3_dbc": result["spur3_dbc"],
            "noise_dbfs": result["noise_dbfs"],
            "peak_counts": max(np.abs(x.real).max(), np.abs(x.imag).max()),
        })
    return rows


def print_sweep(rows):
    """Print the sweep as a table. 'error' = deviation from 1 dB per dB."""
    print(f"{'gain':>5} {'tone':>8} {'error':>7} {'image':>7} {'spur3':>7} "
          f"{'noise':>8} {'peak':>6}")
    ref = rows[len(rows) // 2]                          # middle of the sweep
    for r in rows:
        expected = ref["tone_dbfs"] + (r["rx_gain_db"] - ref["rx_gain_db"])
        print(f"{r['rx_gain_db']:5.0f} {r['tone_dbfs']:8.2f} "
              f"{r['tone_dbfs'] - expected:+7.2f} {r['image_dbc']:7.1f} "
              f"{r['spur3_dbc']:7.1f} {r['noise_dbfs']:8.1f} "
              f"{r['peak_counts']:6.0f}")
    

def main():
    """Run one loopback capture, save it, and print the measurements."""
    sdr = pluto_io.connect()
    x, settings = acquire(sdr,rx_gain_db=30)

    # Save BEFORE analyzing
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    base = DATA_DIR / f"loopback_{datetime.now():%Y%m%d_%H%M%S}"
    np.save(base.with_suffix(".npy"), x)
    base.with_suffix(".json").write_text(json.dumps(settings, indent=2))
    print(f"saved {base}.npy and .json")

    # Use the recorded settings, not config: they describe THIS capture.
    fs, f_tone = settings["sample_rate"], settings["f_tone"]
    result = analyze(x, fs, f_tone)
    for name, value in result.items():
        if name not in ("f", "P_db"):           # skip the plotting arrays
            print(f"{name:12s} {value:12.2f}")

    # acquire() has returned, so TX should be off. Verify it.
    x_off = pluto_io.capture(sdr, len(x))
    off = analyze(x_off, fs, f_tone)
    print(f"tone level: {result['tone_dbfs']:.1f} dBFS with TX on, "
          f"{off['tone_dbfs']:.1f} dBFS after stop_tx")
    if off["tone_dbfs"] > off["noise_dbfs"] + 20:
        print("WARNING: tone still present after stop_tx. Unplug the Pluto.")


if __name__ == "__main__":
    main()