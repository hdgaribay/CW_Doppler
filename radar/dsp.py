"""Signal processing for the CW Doppler radar.

Pure functions (arrays in, arrays out, no hardware). The chain, in order:
mixdown -> decimate -> remove_clutter -> spectrum_db / spectrogram_db
-> peak_freq -> doppler_to_velocity.

The decimation filters are designed once, when this module is imported.
"""
import numpy as np
from scipy import signal, constants
from . import config
stages = [10,10,5]
pb_edges = [1000,1000,400] # passband edges for decimation filters
sb_edges = [99000,9000,1000]

def mixdown(x,fs,f_shift,n0 = 0):
    """Shift x down in frequency by f_shift Hz (a tone at f_shift moves to 0 Hz).

    Used to move the 100 kHz TX tone, and the echoes around it, to 0 Hz.
    n0 is the index of x's first sample; pass a running count when processing
    a stream in pieces, so the oscillator's phase continues across buffers.
    """
    n = n0 + np.arange(len(x))
    x_shifted = x * np.exp(-1j*2*np.pi*(f_shift/fs)*n)
    return x_shifted

def design_stage(fs_in,passedge,stopedge):
    """Design one low-pass FIR stage of the decimator (Parks-McClellan).

    Passes 0..passedge Hz, blocks stopedge Hz and above, at input rate fs_in.
    The tap count comes from Kaiser's estimate for 80 dB stopband attenuation
    ((80 - 8) / (2.285 * transition width)), made odd.
    Returns the filter coefficients.
    """
    delta_w = 2*np.pi*(stopedge-passedge)/(fs_in)
    est = 72/(2.285*delta_w) # kaiser method for estimated taps
    num_taps = int(np.ceil(est)) | 1 # ensure odd num_taps
    bands = [0,passedge,stopedge,fs_in/2]
    desired = [1,0]
    weight = [1,580]
    coeffs = signal.remez(num_taps,bands,desired,weight = weight,fs = fs_in)
    return coeffs
filters = []
fs_in = config.fs
group_delay_sec = 0
for M,pb,sb in zip(stages,pb_edges,sb_edges):
    h = design_stage(fs_in,pb,sb)
    filters.append((h,M)) # append filter coefficients and decimation factor as a tuple
    group_delay_sec += (len(h)-1)/2 / (fs_in) # group delay in seconds
    fs_in = fs_in/M


def decimate(x):
    """Low-pass filter and downsample x from 1 MSPS to 2 kSPS (3 stages, 10 x 10 x 5).

    Keeps about ±400 Hz around 0 Hz, which covers hand and walking speeds.
    The output is the full convolution, so its first ~18 and last ~10 samples
    are filter start-up and tail: trim them before analysis.
    """
    for h, M in filters:
        x = signal.upfirdn(h, x, down=M)
    return x

def decimate_stage(x, h, M, hist, skip):
    """Filter x with h and keep every Mth sample, continuing from the previous buffer.

    hist: last input samples of the previous buffer (length a multiple of M, >= len(h) - 1).
    skip: index in x of the first sample to keep.
    Returns (y, hist, skip); pass the new hist and skip in with the next buffer.
    """
    z = np.concatenate([hist, x])
    n_out = len(range(skip, len(x), M))
    first = len(hist) // M
    y = signal.upfirdn(h, z[skip:], down=M)
    y = y[first:first + n_out]
    new_hist = z[-len(hist):]
    new_skip = (skip - len(x)) % M
    return y, new_hist, new_skip


class StreamDecimator:
    """decimate() for a live stream: 1 MSPS -> 2 kSPS, remembering state between buffers."""

    def __init__(self):
        """Start with no past samples (zeros) in every stage."""
        self.stages = []
        for h, M in filters:
            n_hist = int(np.ceil((len(h) - 1) / M)) * M
            self.stages.append({"h": h, "M": M, "hist": np.zeros(n_hist, complex), "skip": 0})
    def process(self, x):
        """Decimate the next buffer of the stream; returns its 2 kSPS samples."""
        for s in self.stages:
            x, s["hist"], s["skip"] = decimate_stage(x, s["h"], s["M"], s["hist"], s["skip"])
        return x


def remove_clutter(x,method):
    """Remove the stationary part of the signal (the 0 Hz component).

    Stationary echoes and TX-to-RX leakage all land at 0 Hz and are much
    stronger than a moving target. method="mean" subtracts the average of the
    whole block; it cannot follow clutter that changes during the block.
    """
    if method == "mean":
        return x-np.mean(x)
    raise ValueError(f"unknown method: {method!r}")

def spectrum_db(x,fs,nfft = config.N_fft):
    """Spectrum of the first nfft samples of x, in dB. Returns (f, P_db).

    Hann window; 0 Hz is in the middle (fftshift), negative frequencies first.
    Scaled so a tone of amplitude A reads 20*log10(A) ("dB re 1 count").
    """
    hann_window = signal.get_window("hann",nfft)
    x_win = x * hann_window
    X = np.fft.fftshift(np.fft.fft(x_win, nfft))
    mag = np.abs(X) / np.sum(hann_window)          # tone of amplitude A -> A
    P_db = 20 * np.log10(np.maximum(mag, 1e-12))   # floor: no -inf at exact zeros
    f = np.fft.fftshift(np.fft.fftfreq(nfft, d=1/fs))
    return f, P_db

def peak_freq(f,P_db,guard_hz = config.guard_hz):
    """Frequency of the strongest peak outside ±guard_hz, refined between bins.

    The guard skips the leftover clutter at 0 Hz. Parabolic interpolation on the
    dB values gives a frequency between bins (bias up to about 0.06 Hz).
    Always returns a frequency, even if the spectrum is only noise: checking
    that the peak is strong enough is up to the caller.
    """
    P = P_db.copy() # Create a copy to preserve the original spectrum for interpolation
    mask = np.abs(f) < guard_hz # Identify frequency bins within the guard region around 0 Hz
    P[mask] = -np.inf  # Exclude guard-region bins from peak detection
    k = np.argmax(P) # Find the index of the largest remaining peak
    if k == 0 or k == len(f) - 1:
        return f[k]
    alpha = P_db[k-1]
    beta = P_db[k] # center bin
    gamma = P_db[k+1]
    delta = 1/2 * (alpha-gamma)/(alpha - (2*beta) + gamma) # fractional offset from center bin
    delta_f = f[1] - f[0] # bin spacing
    f_hat = f[k] + delta * delta_f 
    return f_hat


def detect_doppler(f, P_db, threshold_db=15.0, f_max=150.0, guard_hz=config.guard_hz):
    """Doppler (Hz) of the strongest moving target in one spectrum, or NaN if there is none.

    The peak must be threshold_db above the median and higher than both neighbouring
    bins, so the slope of leftover clutter at 0 Hz is not mistaken for a target.
    """
    band = np.abs(f) <= f_max
    fb = f[band]
    P = P_db[band]
    is_peak = np.zeros(len(P), bool)
    is_peak[1:-1] = (P[1:-1] > P[:-2]) & (P[1:-1] > P[2:])
    search = np.where(is_peak & (np.abs(fb) >= guard_hz), P, -np.inf)
    k = np.argmax(search)
    if search[k] - np.median(P) < threshold_db:
        return np.nan
    return peak_freq(fb[k - 1:k + 2], P[k - 1:k + 2], guard_hz=0)

def doppler_to_velocity(f_d,fc = config.fc):
    """Convert a Doppler shift f_d (Hz) to radial velocity (m/s): v = f_d * c / (2 * fc).

    Positive = approaching (verified on hardware in Script 3).
    About 16.5 Hz per m/s at 2.475 GHz.
    """
    c = constants.c
    velocity = f_d * c / (2 * fc)
    return velocity

def spectrogram_db(x, fs, nfft=config.N_fft, hop=config.hop):
    """Spectrum over time: spectrum_db of frames of nfft samples, hop samples apart.

    Returns (t, f, S_db): t = frame center times (s), f = frequencies (Hz),
    S_db = array of shape (len(f), len(t)), one column per frame.
    Only complete frames are used.
    """
    n_frames = 1 + (len(x) - nfft) // hop   # complete frames only
    S_db = np.empty((nfft, n_frames))
    for i in range(n_frames):
        start = i * hop
        f, S_db[:, i] = spectrum_db(x[start:start + nfft], fs, nfft)
    t = (np.arange(n_frames) * hop + nfft / 2) / fs  # frame centers
    return t, f, S_db
    