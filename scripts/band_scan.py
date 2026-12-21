"""Script 3, piece 1: receive-only scan of the ISM band for a quiet carrier.

Tunes to each frequency from 2.405 to 2.475 GHz, listens for 0.5 s, and ranks
the channels from quietest to busiest. Nothing is transmitted.

Run: python -m scripts.band_scan
"""
import numpy as np
from radar import pluto_io, config


def block_rms(x,block = 1000):
    """Return the RMS of x in consecutive blocks of `block` samples."""
    x = x-x.mean()
    n = len(x) // block * block
    blocks = x[:n].reshape(-1, block)
    power = np.abs(blocks) ** 2
    mean_power = np.mean(power,axis = 1)
    return np.sqrt(mean_power)


def scan(sdr,freqs_hz,rx_gain_db=40, n_samples=500_000):
    """Receive-only scan: return the typical and burst RMS (in counts) at each frequency."""

    results = []
    for fc in freqs_hz:
        pluto_io.configure(sdr, fc=fc, rx_gain_db=rx_gain_db)
        x = pluto_io.capture(sdr, n_samples=n_samples)
        rms = block_rms(x)
        med = np.median(rms)
        burst = np.percentile(rms,95)
        results.append({"fc": fc, "typical": med, "burst": burst})
    return results


def main():
    """Scan the ISM band (receive only) and print channels from quietest to busiest."""
    sdr = pluto_io.connect()

    # Candidate carriers, 2.405 to 2.475 GHz in 5 MHz steps.
    # The +1 Hz makes sure arange includes the 2.475 GHz endpoint.
    freqs = np.arange(2.405e9, 2.475e9 + 1, 5e6)

    print(f"Scanning {len(freqs)} frequencies (receive only)...")
    results = scan(sdr, freqs)

    # Sort by burst level, quietest first
    ranked = sorted(results, key=lambda r: r["burst"])

    print(f"{'fc':>9}      {'typical':>8}  {'burst':>8}  {'gap':>6}   (dBFS, gap in dB)")
    for r in ranked:
        typ = 20 * np.log10(r["typical"] / config.adc_full_scale)
        burst = 20 * np.log10(r["burst"] / config.adc_full_scale)
        print(f"{r['fc'] / 1e9:.3f} GHz  {typ:8.1f}  {burst:8.1f}  {burst - typ:6.1f}")

    best = ranked[0]
    print(f"\nQuietest: {best['fc'] / 1e9:.3f} GHz")




if __name__ == "__main__":
    main()

