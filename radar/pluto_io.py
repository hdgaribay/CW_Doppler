import math
import warnings


import adi
import numpy as np


from . import config


def connect(uri = config.uri):
    """Open the Pluto and return the adi.Pluto object.

    Parameters
    ----------
    uri : str
        IIO context URI, e.g. "ip:192.168.2.1" or "usb:2.4.5".

    Returns
    -------
    adi.Pluto
        Connected device object.

    Raises
    ------
    ConnectionError
        If no Pluto answers at `uri`.
    """

    try:
        sdr = adi.Pluto(uri=uri)
    except Exception as e:
        # Re-raise as a specific type with an actionable message.
        # `from e` chains pyadi's (and libiio's) original error underneath.
        raise ConnectionError(f"could not connect to pluto at {uri}. "
        "Is it plugged in? check with iio_info -s"
        ) from e
    return sdr


def configure(sdr, fc=config.fc, fs=config.fs, rx_gain_db=config.rx_gain_db,
              tx_atten_db=config.tx_atten_db, buffer_size=config.rx_buffer_size):
    """Set LOs (rx = tx = fc), sample rate, RF bandwidths (~fs), manual RX gain,
    TX attenuation and buffer size.

    Raises ValueError, before touching the device, if fc is outside
    2.400–2.4835 GHz or tx_atten_db > -20.

    Returns a dict of the settings read back from the device.
    """
    # --- Validation: pure Python, runs before any sdr access ---

    # Write the ALLOWED condition, then negate it. Any comparison with NaN is
    # False, so "inside" is False for NaN and `not inside` rejects it.
    if not (config.ism_lo <= fc <= config.ism_hi):
        raise ValueError(
            f"fc={fc / 1e9:.4f} GHz outside ISM band "
            f"{config.ism_lo / 1e9:.4f}–{config.ism_hi / 1e9:.4f} GHz"
        )
    # Same pattern. Attenuation is negative: -40 is quiet, -10 is loud,
    # so "allowed" means at or below the limit.
    if not (tx_atten_db <= config.tx_atten_max_db):
        raise ValueError(
            f"tx_atten_db={tx_atten_db} dB exceeds limit "
            f"{config.tx_atten_max_db} dB (more negative = quieter)"
        )


    
    sdr.rx_lo = int(fc)
    sdr.tx_lo = int(fc)
    sdr.sample_rate = int(fs)
    sdr.rx_rf_bandwidth = int(fs)
    sdr.tx_rf_bandwidth = int(fs)
    sdr.gain_control_mode_chan0 = "manual"
    sdr.rx_hardwaregain_chan0 = rx_gain_db
    sdr.tx_hardwaregain_chan0 = tx_atten_db
    sdr.rx_destroy_buffer()
    sdr.rx_buffer_size = buffer_size

    settings = {
        "rx_lo": sdr.rx_lo,
        "tx_lo": sdr.tx_lo,
        "sample_rate": sdr.sample_rate,
        "rx_rf_bandwidth": sdr.rx_rf_bandwidth,
        "tx_rf_bandwidth": sdr.tx_rf_bandwidth,
        "gain_control_mode": sdr.gain_control_mode_chan0,
        "rx_gain_db": sdr.rx_hardwaregain_chan0,
        "tx_atten_db": sdr.tx_hardwaregain_chan0,
        "rx_buffer_size": sdr.rx_buffer_size,
    }


    if settings["rx_lo"] != settings["tx_lo"]:
        diff = settings["tx_lo"] - settings["rx_lo"]
        raise RuntimeError(
            f"LO mismatch: rx_lo={settings['rx_lo']} Hz, "
            f"tx_lo={settings['tx_lo']} Hz (diff {diff:+} Hz). "
            "Stationary echoes will not land at DC."
        )

    return settings

def capture(sdr,n_samples,n_flush = 3):
    if n_samples <= 0:
        raise ValueError(f"n_samples must be positive, got {n_samples}")

    # throw away old buffers
    for _ in range(n_flush): 
        sdr.rx()


    # collect so we get at least n_samples
    buf = sdr.rx_buffer_size
    n_calls = math.ceil(n_samples/buf)
    blocks = []
    for _ in range(n_calls):
        blocks.append(sdr.rx())

    # join once, trim the excess and fit dtype
    x = np.concatenate(blocks)[:n_samples].astype(np.complex128)

    # Clip check on I and Q separately: each ADC saturates on its own
    clipped = (np.abs(x.real) >= config.adc_clip_counts) | \
              (np.abs(x.imag) >= config.adc_clip_counts)
    n_clipped = int(np.count_nonzero(clipped))
    if n_clipped:
        warnings.warn(
            f"ADC clipping: {n_clipped} of {n_samples} samples "
            f"({100 * n_clipped / n_samples:.3f}%) have |I| or |Q| >= "
            f"{config.adc_clip_counts}. Lower rx_gain_db or raise TX attenuation.",
            stacklevel=2,
        )

    return x

