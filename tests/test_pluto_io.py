"""Unit tests for radar/pluto_io.py safety checks. No Pluto needed.

Bad requests are tested with sdr=None or a FakeSdr, to prove that unsafe
settings are rejected before anything reaches the hardware.

Run: python -m pytest tests -v
"""
import numpy as np
import pytest

from radar import config, pluto_io

BAD_REQUESTS = [
    ({"fc": 2.5e9},              "fc above ISM band"),
    ({"fc": 2.39e9},             "fc below ISM band"),
    ({"fc": float("nan")},       "fc is NaN"),
    ({"tx_atten_db": -10},       "TX too loud"),
    ({"tx_atten_db": float("nan")}, "TX atten is NaN"),
]


@pytest.mark.parametrize(
    "kwargs",
    [case for case, _ in BAD_REQUESTS],
    ids=[label for _, label in BAD_REQUESTS],
)
def test_configure_rejects_before_touching_device(kwargs):
    """configure() raises ValueError for an unsafe request before using the device."""
    # sdr=None: if the check ran AFTER a device write, we'd get
    # AttributeError ('NoneType' has no attribute ...) instead of ValueError,
    # and this test would fail. So passing proves "validate first".
    with pytest.raises(ValueError):
        pluto_io.configure(None, **kwargs)


BAD_TONES = [
    ({"amplitude": 1.5},             "amplitude above 1"),
    ({"amplitude": 0},               "amplitude zero"),
    ({"amplitude": float("nan")},    "amplitude NaN"),
    ({"n_samples": 0},               "n_samples zero"),
    ({"n_samples": 10.5},            "n_samples not an integer"),
    ({"n_samples": 10_005},          "1000.5 cycles (seam jump)"),
    ({"f_tone": 600e3},              "tone above Nyquist"),
    ({"f_tone": 100_005},            "100_005 Hz in 10_000 samples"),
]


@pytest.mark.parametrize(
    "kwargs",
    [case for case, _ in BAD_TONES],
    ids=[label for _, label in BAD_TONES],
)
def test_start_tone_rejects_before_touching_device(kwargs):
    """start_tone() raises ValueError for bad arguments before using the device (sdr=None)."""
    with pytest.raises(ValueError):
        pluto_io.start_tone(None, **kwargs)

class FakeSdr:
    """Stand-in for adi.Pluto with just the attributes start_tone uses.
    Records calls so tests can check what would have been transmitted."""

    def __init__(self, tx_lo=2_439_999_998, tx_gain=-40, sample_rate=1_000_000):
        """Set the device state that start_tone reads back."""
        self.tx_lo = tx_lo
        self.tx_hardwaregain_chan0 = tx_gain
        self.sample_rate = sample_rate
        self.tx_cyclic_buffer = False
        self.calls = []          # e.g. ["destroy", "tx"]
        self.sent = None         # last array passed to tx()

    def tx_destroy_buffer(self):
        """Record that TX was stopped."""
        self.calls.append("destroy")

    def tx(self, x):
        """Record what would have been transmitted, and whether cyclic mode was on."""
        self.calls.append("tx")
        self.cyclic_at_tx = self.tx_cyclic_buffer
        self.sent = x


UNSAFE_DEVICES = [
    (FakeSdr(tx_lo=2_483_450_000), ValueError,   "emitted freq above ISM band"),
    (FakeSdr(tx_gain=-10),         ValueError,   "device TX too loud"),
    (FakeSdr(sample_rate=2_000_000), RuntimeError, "device fs mismatch"),
]


@pytest.mark.parametrize(
    "sdr, error",
    [(sdr, err) for sdr, err, _ in UNSAFE_DEVICES],
    ids=[label for _, _, label in UNSAFE_DEVICES],
)
def test_start_tone_unsafe_device_never_transmits(sdr, error):
    """An unsafe device state (frequency, TX level, sample rate) raises and never calls tx()."""
    with pytest.raises(error):
        pluto_io.start_tone(sdr)
    # The safety property: an unsafe request must never reach tx().
    assert "tx" not in sdr.calls


def test_start_tone_negative_offset_near_band_top_is_allowed():
    """A tone below the LO near the band top is allowed: the check uses the emitted frequency."""
    # LO + 100 kHz would leave the band, but LO - 100 kHz stays inside:
    # proves the check uses the emitted frequency, not the LO alone.
    sdr = FakeSdr(tx_lo=2_483_450_000)
    pluto_io.start_tone(sdr, f_tone=-100e3)
    assert sdr.calls == ["destroy", "tx"]


def test_start_tone_transmits_clean_scaled_tone():
    """A good request sends one cyclic, correctly scaled tone with all its energy at +f_tone."""
    sdr = FakeSdr()
    x = pluto_io.start_tone(sdr, amplitude=0.5)

    # Stops any old buffer first, then transmits once in cyclic mode.
    assert sdr.calls == ["destroy", "tx"]
    assert sdr.cyclic_at_tx is True
    assert x is sdr.sent

    # Scaled to DAC counts: constant magnitude 0.5 * 2**14.
    assert np.allclose(np.abs(x), 0.5 * 2**14)

    # Single spectral line at +f_tone: all energy in one FFT bin.
    X = np.fft.fft(x)
    f = np.fft.fftfreq(len(x), 1 / sdr.sample_rate)
    k = np.argmax(np.abs(X))
    assert f[k] == pytest.approx(config.f_tone)
    leakage = np.delete(np.abs(X), k).max() / np.abs(X[k])
    assert leakage < 1e-9


def test_start_tone_twice_stops_first_tone():
    """Starting a second tone stops the first one before transmitting again."""
    sdr = FakeSdr()
    pluto_io.start_tone(sdr)
    pluto_io.start_tone(sdr)
    assert sdr.calls == ["destroy", "tx", "destroy", "tx"]
