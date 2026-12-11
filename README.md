# Calibrated CW Doppler Radar with Micro-Doppler Analysis

A 2.4 GHz continuous-wave (CW) Doppler radar built on an **ADALM-Pluto SDR**, with a Python signal-processing chain that measures the signed radial velocity of moving targets in real time, displays their micro-Doppler signatures, and is **validated against an independent reference measurement** with quantified error.

> **Status: in progress.** The DSP module (`radar/dsp.py`) is under development. See [Roadmap](#roadmap) for current progress.

---

## Table of contents

- [Objective](#objective)
- [What the system shows](#what-the-system-shows)
- [Hardware](#hardware)
- [How it works](#how-it-works)
- [System parameters](#system-parameters)
- [Signal-processing chain](#signal-processing-chain)
- [Repository structure](#repository-structure)
- [Setup](#setup)
- [Usage](#usage)
- [Calibration and validation](#calibration-and-validation)
- [Roadmap](#roadmap)
- [Scope and limitations](#scope-and-limitations)
- [Regulatory note](#regulatory-note)
- [References](#references)

---

## Objective

Build a calibrated CW Doppler radar that:

1. Measures the **signed radial velocity** of a moving target (approaching vs. receding) in real time.
2. Displays **micro-Doppler signatures** (how a target's motion changes over time).
3. Is **validated against an independent velocity reference**, with bias, RMSE, and an error budget.

In one sentence: *the radar says the target moved at X m/s; an independent measurement says Y m/s; here is how closely they agree and why.*

## What the system shows

- **Live Doppler spectrum** — power vs. Doppler frequency, updated ≥ 10 times per second
- **Radial velocity estimate** — signed, in m/s
- **Spectrogram** — Doppler vs. time, showing micro-Doppler structure (limbs, fan blades, pendulum swing)
- **Validation plots** — radar velocity vs. reference velocity over time, a scatter plot with fitted line, and a bias/RMSE table

## Hardware

| Item | Role |
|---|---|
| ADALM-Pluto SDR (Rev. C, AD9363, firmware v0.39) | Transmitter and receiver (shared LO, phase-coherent) |
| 2 × 2.4 GHz antennas (directional patch recommended) | Separate TX and RX antennas |
| SMA loopback cable | TX→RX bench testing without radiating |
| Corner reflector (~30 cm, cardboard + aluminum foil) | Repeatable high-RCS test target |
| ESP32 + ranging sensor (ToF lidar or ultrasonic), optional | Independent, live velocity reference |
| Phone camera + [Tracker](https://physlets.org/tracker/), optional | Independent, offline velocity reference |

## How it works

The Pluto transmits a single tone and simultaneously receives its echoes using the same local oscillator. A target moving with radial velocity $v$ shifts the echo frequency by the Doppler frequency

$$
f_d = \frac{2v}{\lambda} = \frac{2 v f_c}{c}
$$

At $f_c = 2.44$ GHz ($\lambda \approx 12.3$ cm), **1 m/s ≈ 16.3 Hz** of Doppler shift.

Because the Pluto delivers **complex (IQ)** samples, positive and negative frequencies are distinguishable: an approaching target produces a counter-clockwise rotating phasor (+$f_d$), a receding target a clockwise one (−$f_d$). This is what gives the radar its sign of velocity.

The transmit tone is offset from the LO by +100 kHz in baseband so that targets are kept away from the receiver's DC offset and LO leakage. Digital mixdown then moves the tone (zero Doppler) to 0 Hz.

## System parameters

| Parameter | Value | Notes |
|---|---|---|
| Carrier $f_c$ | 2.44 GHz | 2.4 GHz ISM band |
| TX waveform | Complex tone at +100 kHz baseband | Cyclic buffer, integer number of cycles |
| RX sample rate | 1 MSPS | Continuous streaming fits USB 2.0 comfortably |
| Output (baseband) rate | 2 kSPS | After 500× decimation |
| Doppler scale | ~16.3 Hz per m/s | |
| Unambiguous Doppler | ±1 kHz (≈ ±61 m/s) | Far above any expected target |
| FFT / STFT window | 512 samples (~0.256 s) | ~3.9 Hz bins, ~0.24 m/s, finer with interpolation |
| Spectrogram hop | 64 samples (~32 ms) | |
| Display rate | ≥ 10 Hz | |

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
remove_clutter suppress the zero-Doppler static return (mean subtraction / high-pass)
   │
   ├──► spectrum_db     Hann-windowed FFT → Doppler spectrum (dB)
   │        │
   │        ▼
   │    peak_freq       strongest bin outside a guard band, parabolic interpolation
   │        │
   │        ▼
   │    doppler_to_velocity   v = f_d · c / (2 f_c)
   │
   └──► spectrogram_db  STFT → micro-Doppler spectrogram
```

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
doppler-radar/
├── radar/                  # reusable package
│   ├── __init__.py
│   ├── config.py           # all parameters in one place (fc, fs, tone offset, gains, ...)
│   ├── dsp.py              # mixdown, decimate, clutter removal, spectrum, peak, velocity, spectrogram
│   └── pluto_io.py         # Pluto setup and capture helpers
├── scripts/                # one script per milestone
│   ├── test_dsp_sim.py     # DSP acceptance test on synthetic data
│   ├── loopback_tone.py    # TX→RX cable test: gain staging, image, DC, clipping
│   ├── capture.py          # over-the-air captures saved to data/raw/
│   ├── stream_test.py      # continuous streaming / dropped-sample check
│   ├── synthetic_doppler.py# Level-1 calibration (injected vs. measured Doppler)
│   ├── live_radar.py       # live spectrum, velocity, spectrogram (pyqtgraph)
│   └── validate.py         # radar vs. reference: overlay, scatter, bias/RMSE
├── tests/                  # unit tests for DSP functions
├── data/
│   ├── raw/                # raw IQ captures (.npy, not committed)
│   ├── calibration/        # synthetic Doppler results
│   └── reference/          # lidar / video reference measurements
├── figures/                # saved plots
├── notes/
│   └── lab_notebook.md     # dated log of experiments and observations
├── docs/                   # datasheets, papers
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

Run scripts from the repository root as modules so `radar` is importable:

```bash
python -m scripts.test_dsp_sim
python -m scripts.loopback_tone
python -m scripts.live_radar
```

Connection URI: `ip:192.168.2.1` is stable across replugs; `usb:x.y.z` addresses can change.

**RF setup by stage**

| Stage | TX port | RX port |
|---|---|---|
| Loopback tests | SMA cable to RX, TX attenuation ≈ −40 dB | (same cable) |
| Over-the-air | 2.4 GHz antenna | 2.4 GHz antenna, close to TX, same pointing direction |

Always keep receive gain in **manual** mode; AGC changes between buffers break coherent processing.

## Calibration and validation

**Level 1: electronics (synthetic Doppler).** Transmit the tone at 100 kHz + Δ. The static leakage then appears as a target with a known Doppler Δ. Measure Δ = 0, ±5, ±25, ±100 Hz and verify that magnitude and sign are recovered. The Δ = 0 reading defines the zero-velocity offset. TX buffer lengths are chosen so the tone completes an integer number of cycles (e.g. N = 40,000 for Δ = 25 Hz).

**Level 2: physics (optional).** A corner reflector on a pendulum has a predictable velocity: period $T = 2\pi\sqrt{L/g}$, peak speed ≈ $A\omega$. It also produces a clean sinusoidal micro-Doppler trace.

**Level 3: independent reference.** Radar velocity is compared against an independent, time-aligned measurement (ESP32 lidar/ultrasonic, or phone video analyzed in Tracker).

**Test matrix**

| Variable | Values |
|---|---|
| Speed | ~0.3, ~1, ~2 m/s |
| Distance | 1, 3, 5 m |
| Direction | approaching, receding |
| Angle off boresight | 0°, 30°, 60° (expect ≈ $v\cos\theta$) |

**Success criteria (initial targets)**

- Synthetic Doppler error < 0.5 Hz with correct sign on every run
- Corner reflector at 1–5 m: bias < 0.05 m/s, RMSE < 0.1 m/s vs. reference
- Off-boresight measurements within ~10 % of $v\cos\theta$
- Live display ≥ 10 Hz with < 0.5 s latency

**Error budget considered:** cosine (aspect) angle, bistatic geometry of separate TX/RX antennas, spectral resolution and interpolation, reference-sensor noise (amplified by differentiation), time alignment, and target extent for people.

## Roadmap

- [x] Environment, Pluto drivers, firmware update (v0.39), connectivity checks
- [ ] **Script 1:** `radar/dsp.py` + synthetic acceptance test *(in progress)*
- [ ] **Script 2:** `pluto_io.py` + TX→RX loopback tone test
- [ ] **Script 3:** over-the-air captures, first hand-wave Doppler
- [ ] **Script 4:** continuous streaming / dropped-sample test
- [ ] **Script 5:** synthetic Doppler calibration table
- [ ] **Script 6:** live display (spectrum, velocity, spectrogram)
- [ ] **Script 7:** validation against independent reference (bias, RMSE, error budget)
- [ ] Micro-Doppler gallery: pendulum, fan, walking, with physics comparisons
- [ ] Stretch: spectrogram-based CNN motion classifier
- [ ] Write-up

## Scope and limitations

**In scope:** a single dominant moving target, signed radial velocity, micro-Doppler signatures, calibration and validation.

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