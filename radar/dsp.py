import numpy as np
from scipy import signal, constants
from . import config
stages = [10,10,5] 
pb_edges = [1000,1000,400] # passband edges for decimation filters
sb_edges = [99000,9000,1000]

def mixdown(x,fs,f_shift,n0 = 0):
    n = n0 + np.arange(len(x))
    x_shifted = x * np.exp(-1j*2*np.pi*(f_shift/fs)*n)
    return x_shifted

def design_stage(fs_in,passedge,stopedge):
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
    for h, M in filters:
        x = signal.upfirdn(h, x, down=M)
    return x

def remove_clutter(x,method):
    if method == "mean":
        return x-np.mean(x)
    raise ValueError(f"unknown method: {method!r}")

def spectrum_db(x,fs,nfft = config.N_fft):
    hann_window = signal.get_window("hann",nfft)
    x_win = x * hann_window
    X = np.fft.fftshift(np.fft.fft(x_win, nfft))
    mag = np.abs(X) / np.sum(hann_window)          # tone of amplitude A -> A
    P_db = 20 * np.log10(np.maximum(mag, 1e-12))   # floor: no -inf at exact zeros
    f = np.fft.fftshift(np.fft.fftfreq(nfft, d=1/fs))
    return f, P_db

def peak_freq(f,P_db,guard_hz = config.guard_hz): 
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

def doppler_to_velocity(f_d,fc = config.fc):
    c = constants.c 
    velocity = f_d * c / (2 * fc)
    return velocity

def spectrogram_db(x, fs, nfft=config.N_fft, hop=config.hop):
    n_frames = 1 + (len(x) - nfft) // hop   # complete frames only
    S_db = np.empty((nfft, n_frames))
    for i in range(n_frames):
        start = i * hop
        f, S_db[:, i] = spectrum_db(x[start:start + nfft], fs, nfft)
    t = (np.arange(n_frames) * hop + nfft / 2) / fs  # frame centers
    return t, f, S_db
    