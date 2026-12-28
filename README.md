# Calibrated CW Doppler Radar with Micro-Doppler Analysis

A 2.4 GHz continuous-wave (CW) Doppler radar built on an **ADALM-Pluto SDR**, with a Python signal-processing chain that measures the signed radial velocity of a moving target in real time, displays its micro-Doppler signature, and is **checked against an independent video measurement** with an error budget.

![Live display while waving a hand](figures/live_radar.png)

*Live display while waving a hand in front of the antennas: velocity readout, Doppler spectrum, spectrogram, and detected velocity.*

**In short**

- Live signed velocity, spectrum and spectrogram, with no dropped buffers in the first live run
- Known Doppler shifts, sent through a cable, are measured to within 0.05 Hz (3 mm/s) away from zero speed
- Against video of a swinging reflector: bias +0.002 m/s, but RMSE 0.15 m/s, which **misses** the 0.1 m/s target ([details](#results))

---

## Table of contents

- [Objective](#objective)
- [What the system shows](#what-the-system-shows)
- [Results](#results)
- [Hardware](#hardware)
- [How it works](#how-it-works)
- [System parameters](#system-parameters)
- [Signal-processing chain](#signal-processing-chain)
- [Repository structure](#repository-structure)
- [Setup](#setup)
- [Usage](#usage)
- [Calibration and validation](#calibration-and-validation)
- [Scope and limitations](#scope-and-limitations)
- [Regulatory note](#regulatory-note)
- [References](#references)

---

## Objective

Build a calibrated CW Doppler radar that:

1. Measures the **signed radial velocity** of a moving target (approaching vs. receding) in real time.
2. Displays **micro-Doppler signatures** (how a target's motion changes over time).
3. Is **validated against an independent velocity reference**, with bias, RMSE, and an error budget.


## What the system shows

- **Live Doppler spectrum**: power vs. Doppler frequency, updated with every receive buffer (about 15 times per second)
- **Radial velocity estimate**: signed, in m/s, or "no target"
- **Spectrogram**: Doppler vs. time, showing how the motion changes
- **Validation plots**: radar velocity vs. video velocity over time, a scatter plot, and a bias/RMSE table

## Results

### Known Doppler shift, through a cable

The Pluto transmits at 100 kHz + Δ into its own receiver, which looks exactly like a target with Doppler shift Δ.

| Δ (Hz) | Equivalent speed | Bias |
|---:|---:|---:|
| ±25 | ±1.51 m/s | 0.05 Hz (3 mm/s) |
| ±100 | ±6.06 m/s | 0.05 Hz (3 mm/s) |
| ±5 | ±0.30 m/s | 0.28 Hz (17 mm/s), next to the guard band |

The sign was correct for all six shifts. A simulated cable gives the same bias, so it comes from the peak interpolation and the guard band, not from the radio.

The ±5 Hz row uses the first detection rule. The final rule, used by the live radar, reports speeds below about 0.4 m/s as "no target".

### Swinging reflector, compared with video

A foil corner reflector on a pendulum, 1.1 m from the antennas, was filmed from below and tracked by hand in [Tracker](https://physlets.org/tracker/).

![Radar and video velocity for three takes](figures/validation.png)

| Take | Readings | Bias (m/s) | RMSE (m/s) | Radar speed / video speed |
|---|---:|---:|---:|---:|
| pendulum2 | 39 | +0.014 | 0.110 | 0.95 |
| pendulum3 | 66 | 0.000 | 0.185 | 0.83 |
| pendulum4 | 54 | −0.003 | 0.127 | 0.94 |
| **All** | **159** | **+0.002** | **0.151** | **0.90** |

- The radar follows the motion with the right sign and shape, but reads about 10% low overall. The bias alone hides this, because errors on approaching and receding swings cancel.
- Most of the error is in the first full swing after the release (RMSE 0.21 m/s). After it, the RMSE is 0.06 m/s, about what the known error sources add up to (0.05 m/s). This split was made after seeing the results, and the cause of the first-swing error is not known.
- One value per take is fitted: the shift between the radar's and the camera's clocks. Neighbouring readings share most of their samples, so 159 readings are roughly 20 independent ones.

### Success criteria

| Criterion | Result |
|---|---|
| Synthetic Doppler error < 0.5 Hz, correct sign | **Met** (at most 0.28 Hz) |
| Bias < 0.05 m/s against the reference | **Met** at 1.1 m (+0.002 m/s) |
| RMSE < 0.1 m/s against the reference | **Not met** (0.151 m/s) |
| Reflector at 3 m and 5 m | Not tested |
| Off-boresight within about 10% of $v\cos\theta$ | Not tested |
| Live display ≥ 10 Hz with < 0.5 s latency | About 15 updates per second by design. Latency not measured |

The full record of every experiment, including mistakes and corrections, is in the [lab notebook](notes/lab_notebook.md).

## Hardware

| Item | Role |
|---|---|
| ADALM-Pluto SDR (Rev. C, AD9363, firmware v0.39) | Transmitter and receiver, both locked to one 40 MHz reference |
| 2 antennas (the ones supplied with the Pluto) | Separate TX and RX antennas |
| SMA cable | TX→RX bench testing without radiating |
| Corner reflector (cardboard box corner + aluminum foil) | Test target for the validation |
| Phone camera + [Tracker](https://physlets.org/tracker/) | Independent velocity reference |

## How it works

The Pluto transmits a single tone and receives its echoes at the same time. Transmitter and receiver have separate synthesizers locked to the same reference clock, so a stationary echo shows no frequency shift. A target moving with radial velocity $v$ shifts the echo frequency by the Doppler frequency

$$
f_d = \frac{2v}{\lambda} = \frac{2 v f_c}{c}
$$

At $f_c = 2.475$ GHz ($\lambda \approx 12.1$ cm), **1 m/s ≈ 16.5 Hz** of Doppler shift.

Because the Pluto delivers **complex (IQ)** samples, positive and negative frequencies are distinguishable: an approaching target produces a counter-clockwise rotating phasor (+$f_d$), a receding target a clockwise one (−$f_d$). This is what gives the radar its sign of velocity.

The transmit tone is offset from the LO by +100 kHz in baseband so that targets are kept away from the receiver's DC offset and LO leakage. Digital mixdown then moves the tone (zero Doppler) to 0 Hz.

## System parameters

| Parameter | Value | Notes |
|---|---|---|
| Carrier $f_c$ | 2.475 GHz | Quietest of 15 channels in a scan of the 2.4 GHz ISM band |
| TX waveform | Complex tone at +100 kHz baseband | Cyclic buffer, integer number of cycles |
| RX sample rate | 1 MSPS | Continuous streaming fits USB 2.0 comfortably |
| Output (baseband) rate | 2 kSPS | After 500× decimation |
| Doppler scale | ~16.5 Hz per m/s | |
| Unambiguous Doppler | ±1 kHz (≈ ±61 m/s) | Decimator passes ±400 Hz; detection searches ±150 Hz (≈ ±9 m/s) |
| Detection | ≥ 15 dB above the median | True spectral peaks outside ±4 Hz only |
| Minimum speed | about 0.4 m/s | Slower targets are hidden by the clutter at 0 Hz |
| FFT / STFT window | 512 samples (~0.256 s) | ~3.9 Hz bins, ~0.24 m/s, finer with interpolation |
| Spectrogram hop | 64 samples (~32 ms) | |
| Display rate | about 15 Hz | One update per 65,536-sample buffer (65.5 ms) |
| TX attenuation / RX gain | −40 dB / 40 dB | Over the air; TX is limited to −20 dB in software |

## Signal-processing chain

```
Pluto RX (1 MSPS, complex)
   │
   ▼
mixdown        multiply by exp(-j·2π·f_tone·n/fs), n continuous across buffers
   │           → static returns (zero Doppler) move to 0 Hz
   ▼
decimate       3-stage FIR decimator, 10 × 10 × 5 = 500×  → 2 kSPS
   │
   ▼
frames         512 samples (0.256 s), a new one every 64 samples (32 ms)
   │
   ▼
remove_clutter subtract the mean of each frame → removes static echoes and leakage
   │
   ▼
spectrum_db    Hann-windowed FFT → Doppler spectrum (dB), one spectrogram column
   │
   ▼
detect_doppler strongest true peak outside ±4 Hz and ≥ 15 dB above the median,
   │           parabolic interpolation, otherwise "no target"
   ▼
doppler_to_velocity   v = f_d · c / (2 f_c)
```

**Why "true peak":** the leftover clutter line at 0 Hz is wider than the guard band, so the strongest bin outside the guard is often just its slope. Accepting only bins higher than both neighbours cut the false detections in a recording with nothing moving from 20 of 305 frames to 0. A high-pass clutter filter was also tested and did not help.

**Live operation:** a reader thread only calls `rx()` and queues the buffers, while the main thread processes and draws. The decimator keeps its filter state between buffers (`StreamDecimator`), and its output is identical to filtering the whole recording at once. Processing takes about 3 ms per 65.5 ms buffer.

### Decimation design

The band of interest after mixdown is within a few hundred Hz of 0 Hz (walking ≈ ±25 Hz, hand ≈ ±50 Hz, fan blade tips up to ≈ ±300 Hz). Strong out-of-band signals (the Pluto's DC spike at −100 kHz after mixdown, the TX IQ image at −200 kHz, Wi-Fi interference) must not alias into that band.

**Specs:** passband ±400 Hz (final), stopband edge 1 kHz, ≥ 80 dB stopband attenuation per stage, ≤ 0.5 dB passband ripple, linear-phase FIR (Parks–McClellan).

Each intermediate stage only needs to stop what would fold into the final ±1 kHz band, so its stopband edge is $f_{s,\text{out}} - 1\ \text{kHz}$:

| Stage | $f_s$ in → out | Passband edge | Stopband edge | Approx. taps |
|---|---|---|---|---|
| 1 (÷10) | 1 MHz → 100 kHz | 1 kHz | 99 kHz | ~53 |
| 2 (÷10) | 100 kHz → 10 kHz | 1 kHz | 9 kHz | ~63 |
| 3 (÷5) | 10 kHz → 2 kHz | 400 Hz | 1 kHz | ~85 |

A single-stage design would need ~8,000 taps for the same specs. Filters are designed once at import and applied with polyphase filtering (`scipy.signal.upfirdn`). The total group delay is tracked so radar and reference data can be time-aligned.

## Repository structure

```
CW_Doppler/
├── radar/                    # reusable package
│   ├── config.py             # all parameters and safety limits in one place
│   ├── dsp.py                # mixdown, decimation, clutter, spectrum, detection, velocity
│   └── pluto_io.py           # Pluto setup, capture and transmit, with safety checks
├── scripts/
│   ├── test_dsp_sim.py       # DSP acceptance test on synthetic data
│   ├── loopback_tone.py      # TX→RX cable test: gain, image, DC, clipping
│   ├── band_scan.py          # receive-only scan for a quiet carrier
│   ├── capture.py            # over-the-air recordings saved to data/raw/
│   ├── plot_capture.py       # spectrogram and velocity of a recording
│   ├── stream_test.py        # dropped-sample check from rx() timing
│   ├── dsp_timing.py         # processing time per buffer
│   ├── synthetic_doppler.py  # known Doppler shifts through a cable
│   ├── live_radar.py         # live display (pyqtgraph)
│   └── validate.py           # radar vs. video: overlay, scatter, bias/RMSE
├── tests/                    # unit tests for the transmit and capture safety checks
├── data/
│   ├── raw/                  # recordings and videos (not in the repository)
│   └── reference/            # tracked video positions and validation results
├── figures/
├── notes/lab_notebook.md     # dated log of experiments and observations
├── environment.yml
└── README.md
```

## Setup

### 1. Python environment

```bash
conda env create -f environment.yml
conda activate doppler
```

`environment.yml` installs everything from conda-forge, including **libiio and pylibiio on the 0.2x series** (required by pyadi-iio). Avoid installing `pylibiio` with pip; it installs bindings without the underlying C library.

### 2. Pluto

1. **Windows:** install the PlutoSDR USB driver from Analog Devices before connecting.
2. Connect the Pluto using its **data** micro-USB port (the middle one).
3. Update the firmware to the latest release: copy `pluto.frm` from the [plutosdr-fw releases](https://github.com/analogdevicesinc/plutosdr-fw/releases) onto the PlutoSDR drive, then **eject** (do not unplug) and wait for it to reappear.
4. **macOS only:** the default USB Ethernet mode (RNDIS) is not supported. Either use the `usb:` URI from `iio_info -s`, or set `usb_ethernet_mode = ncm` under `[SYSTEM]` in the drive's `config.txt` and eject.

### 3. Verify

```bash
iio_info -s
python -c "import iio, adi; print(iio.version); print(iio.scan_contexts())"
python -c "import adi; sdr=adi.Pluto('ip:192.168.2.1'); x=sdr.rx(); print(len(x), abs(x).max())"
```

Expected: libiio `v0.2x`, a PlutoSDR context listed, and a non-zero capture.

## Usage

Run scripts from the repository root as modules so `radar` is importable, for example `python -m scripts.live_radar`.

| Script | Needs the Pluto | Transmits |
|---|---|---|
| `test_dsp_sim`, `dsp_timing` | no | no |
| `plot_capture`, `validate` | no (needs recordings in `data/raw/`) | no |
| `band_scan`, `stream_test` | yes | no |
| `loopback_tone`, `synthetic_doppler` | yes | **yes, cable only** |
| `capture`, `live_radar` | yes | **yes, over the air** |

Close the live window or press Ctrl-C to stop transmitting, and wait for the `Stopped.` line. If the program is killed, unplug the Pluto: it then has no chance to switch the transmitter off.

Unit tests: `python -m pytest tests`

Connection URI: `ip:192.168.2.1` is stable across replugs; `usb:x.y.z` addresses can change.

**RF setup by stage**

| Stage | TX port | RX port |
|---|---|---|
| Loopback tests | SMA cable to RX, TX attenuation ≈ −40 dB | (same cable) |
| Over-the-air | 2.4 GHz antenna | 2.4 GHz antenna, close to TX, same pointing direction |

Turn off nearby Wi-Fi and Bluetooth while recording. Always keep receive gain in **manual** mode; AGC changes between buffers break coherent processing.

## Calibration and validation

**Level 1: electronics (synthetic Doppler).** `synthetic_doppler.py` transmits the tone at 100 kHz + Δ through a cable, for Δ = 0, ±5, ±25 and ±100 Hz. The TX buffer (200,000 samples) holds a whole number of cycles for every Δ; otherwise the jump at its seam would create false Doppler lines.

**Level 2: independent reference.** `validate.py` compares the radar with a video of the same motion. The reflector's back corner, the point the radar effectively measures, was clicked in Tracker at 15 to 20 points per second. The radar side runs the same `LiveProcessor` code as the live display.

A comparison with the pendulum formula was planned but dropped: the light, large reflector swings more slowly than the formula predicts, probably because of the air it drags along.

**Error budget** (speeds up to about 1 m/s)

| Source | Size (m/s) |
|---|---:|
| Radar frame blending (0.256 s frames) | about 0.03 |
| Video tracking and smoothing | 0.02 to 0.04 |
| Video scale (±2%) | up to 0.02 |
| Direction of motion | about 0.01 |
| Radar interpolation | 0.003, up to 0.02 near the minimum speed |
| Radar jitter, strong tone | 0.0001 |
| **Combined** | **about 0.05** |

**Not tested yet:** distances of 3 and 5 m, angles of 30° and 60°, speeds around 2 m/s, and walking people.

## Scope and limitations

**In scope:** a single dominant moving target, signed radial velocity, micro-Doppler signatures, calibration and validation.

**Known limitations**

- **Slow targets:** below about 0.4 m/s the radar reports "no target".
- **Fast changes:** each reading averages over 0.256 s, so quick reversals read low (about 13% for a hand waving 2.5 times per second, in simulation).
- **Extended targets:** the reading follows the strongest reflector, for example the palm, not the fastest part.
- **RMSE target not met,** and the first-swing error in the validation is unexplained.

**Out of scope:**

- **Range measurement** — a CW radar has no range resolution.
- **Angle of arrival** — single receive channel.
- **Separating multiple targets at the same speed.**
- **Long-range or outdoor operation** — low transmit power, short-range antennas.

Hardware limits that shaped the design: 20 MHz instantaneous bandwidth (irrelevant for CW Doppler), USB 2.0 throughput (≈ 5 MSPS sustained, so 1 MSPS is used), 12-bit ADC dynamic range (static clutter and TX→RX leakage are the practical sensitivity limit, not thermal noise), and an unshielded board.

## Regulatory note

All transmissions stay inside the 2.400–2.4835 GHz ISM band at minimum practical power. Loopback tests use a cable. Users are responsible for complying with local regulations for intentional radiators.

## References

- M. Lichtman, *PySDR: A Guide to SDR and DSP using Python* — [pysdr.org](https://pysdr.org)
- Analog Devices, ADALM-Pluto documentation and [pyadi-iio](https://github.com/analogdevicesinc/pyadi-iio)
- M. A. Richards, *Fundamentals of Radar Signal Processing*
