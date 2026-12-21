"""Talk to the ADALM-Pluto: connect, configure, receive and transmit.

The only module that imports adi (pyadi-iio). Every setting is checked against
the safety limits in config.py (ISM band, TX attenuation) before it reaches
the hardware.
"""
import math
import warnings

import adi
import operator, numpy as np

from . import config


# 1. CONNECT TO THE PLUTO SDR


def connect(uri=config.uri):
    """Connect to the Pluto SDR and return the device object."""

    try:
        # Create a Pluto SDR object using the specified connection address
        sdr = adi.Pluto(uri=uri)

    except Exception as e:
        # If connection fails, display a more helpful error message
        raise ConnectionError(
            f"could not connect to pluto at {uri}. "
            "Is it plugged in? check with iio_info -s"
        ) from e

    # Return the connected Pluto SDR object
    return sdr


# 2. CONFIGURE THE PLUTO SDR
def configure(sdr, fc=config.fc, fs=config.fs, rx_gain_db=config.rx_gain_db,
              tx_atten_db=config.tx_atten_db, buffer_size=config.rx_buffer_size):
    """Configure Pluto frequency, sampling rate, gain and buffer size."""

    # Check that the center frequency is within the allowed ISM band
    if not (config.ism_lo <= fc <= config.ism_hi):
        raise ValueError(
            f"fc={fc / 1e9:.4f} GHz outside ISM band "
            f"{config.ism_lo / 1e9:.4f}–{config.ism_hi / 1e9:.4f} GHz"
        )

    # Check that TX attenuation is sufficiently negative
    # More negative attenuation means a quieter transmitted signal
    if not (tx_atten_db <= config.tx_atten_max_db):
        raise ValueError(
            f"tx_atten_db={tx_atten_db} dB exceeds limit "
            f"{config.tx_atten_max_db} dB"
        )

    # Set the receiver and transmitter center frequencies
    sdr.rx_lo = int(fc)
    sdr.tx_lo = int(fc)

    # Set the sampling frequency
    sdr.sample_rate = int(fs)

    # Set the receiver and transmitter RF bandwidths
    sdr.rx_rf_bandwidth = int(fs)
    sdr.tx_rf_bandwidth = int(fs)

    # Disable automatic gain control and use manual RX gain
    sdr.gain_control_mode_chan0 = "manual"
    sdr.rx_hardwaregain_chan0 = rx_gain_db

    # Set transmitter attenuation
    sdr.tx_hardwaregain_chan0 = tx_atten_db

    # Clear the existing RX buffer before changing its size
    sdr.rx_destroy_buffer()

    # Set the number of samples collected in each RX buffer
    sdr.rx_buffer_size = buffer_size

    # Read back the settings from the Pluto to check their values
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

    # Check that the receiver and transmitter frequencies match
    if settings["rx_lo"] != settings["tx_lo"]:
        diff = settings["tx_lo"] - settings["rx_lo"]

        # Raise an error if the TX and RX frequencies are different
        raise RuntimeError(
            f"LO mismatch: rx_lo={settings['rx_lo']} Hz, "
            f"tx_lo={settings['tx_lo']} Hz (diff {diff:+} Hz). "
            "Stationary echoes will not land at DC."
        )

    # Return the dictionary containing the configured settings
    return settings


# 3. CAPTURE IQ SAMPLES FROM THE PLUTO SDR

def capture(sdr, n_samples, n_flush=3):
    """Receive n_samples IQ samples and return them as a complex128 array.

    First throws away n_flush buffers (old samples, and time for the radio to
    settle after a change). Warns if any sample reaches the ADC clipping level.
    """

    # Check that the requested number of samples is positive
    if n_samples <= 0:
        raise ValueError(f"n_samples must be positive, got {n_samples}")

    # Discard the first few RX buffers to avoid using old samples
    for _ in range(n_flush):
        sdr.rx()

    # Get the number of samples contained in each RX buffer
    buf = sdr.rx_buffer_size

    # Calculate how many buffer reads are needed to collect enough samples
    # math.ceil rounds up so that we collect at least n_samples
    n_calls = math.ceil(n_samples / buf)

    # Create an empty list to store the received buffers
    blocks = []

    # Collect the required number of RX buffers
    for _ in range(n_calls):
        blocks.append(sdr.rx())

    # Join all buffers into one array, keep exactly n_samples,
    # and convert the samples to complex128
    x = np.concatenate(blocks)[:n_samples].astype(np.complex128)

    # Check whether either the I or Q component reaches the ADC clipping threshold
    clipped = (
        (np.abs(x.real) >= config.adc_clip_counts) |  # Check for clipping in I
        (np.abs(x.imag) >= config.adc_clip_counts)    # Check for clipping in Q
    )

    # Count how many samples are clipped
    n_clipped = int(np.count_nonzero(clipped))

    # If any samples are clipped, display a warning
    if n_clipped:
        warnings.warn(
            f"ADC clipping: {n_clipped} of {n_samples} samples "
            f"({100 * n_clipped / n_samples:.3f}%) have |I| or |Q| >= "
            f"{config.adc_clip_counts}. Lower rx_gain_db or raise TX attenuation.",
            stacklevel=2,
        )

    # Return the captured IQ samples
    return x

def start_tone(sdr,f_tone = config.f_tone, amplitude = 0.5, n_samples = 10000, fs= config.fs):
    """Start transmitting a continuous tone at tx_lo + f_tone. Returns the TX buffer.

    The buffer repeats forever (cyclic) until stop_tx(). It must hold a whole
    number of tone cycles, or the jump at the seam creates fake Doppler lines.
    Checks the arguments first, then the device (sample rate, emitted frequency
    inside the ISM band, TX attenuation within the limit); nothing is
    transmitted if any check fails. amplitude is a fraction of TX full scale.
    """

    if not (0 < amplitude <= 1):
        raise ValueError(f"amplitude={amplitude} must satisfy 0 < amplitude <= 1")

    try:
        n_samples = operator.index(n_samples)   # accepts int and np.int64, rejects 10.5
    except TypeError:
        raise ValueError(f"n_samples={n_samples!r} must be an integer") from None
    if n_samples <= 0:
        raise ValueError(f"n_samples={n_samples} must be positive")

    if not (abs(f_tone) < fs / 2):
        raise ValueError(f"|f_tone|={abs(f_tone)} Hz must be below fs/2={fs / 2} Hz")


    n_cycles = f_tone * n_samples / fs
    if abs(n_cycles - round(n_cycles)) > 1e-6:
        raise ValueError(
            f"n_samples={n_samples} holds {n_cycles:.6f} cycles of {f_tone} Hz; "
            f"needs an integer (period = {fs / f_tone:g} samples)"
        )

    # Device checks: read back what the hardware will actually do

    if sdr.sample_rate != int(fs):
        raise RuntimeError(
            f"device sample_rate={sdr.sample_rate} != fs={fs}; tone would be "
            "at the wrong frequency and the cycle check would be invalid"
        )

    f_emit = sdr.tx_lo + f_tone                 # what actually goes on the air
    if not (config.ism_lo <= f_emit <= config.ism_hi):
        raise ValueError(
            f"emitted frequency {f_emit / 1e9:.6f} GHz outside ISM band "
            f"{config.ism_lo / 1e9:.4f}–{config.ism_hi / 1e9:.4f} GHz"
        )

    tx_gain = sdr.tx_hardwaregain_chan0
    if not (tx_gain <= config.tx_atten_max_db):
        raise ValueError(
            f"device TX attenuation {tx_gain} dB exceeds limit "
            f"{config.tx_atten_max_db} dB"
        )
    
    n = np.arange(n_samples)
    x = amplitude * 2**14 * np.exp(2j * np.pi * f_tone * n / fs)
    stop_tx(sdr)                    # pyadi refuses tx() while a cyclic buffer is active
    sdr.tx_cyclic_buffer = True     # must be set before tx()
    sdr.tx(x)
    return x


def stop_tx(sdr):
    """Stop transmitting (deletes the cyclic TX buffer). Safe to call when not transmitting."""
    sdr.tx_destroy_buffer()