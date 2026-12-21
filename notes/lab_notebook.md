# Lab notebook

Blanks marked **[fill in]** need to be completed by hand.

Conventions: levels in dBFS use |code| = 2048 as 0 dBFS. dBc is relative to the
100 kHz tone. "Noise" is the spectrum median per 20 Hz bin (Hann, nfft = 50,000),
which reads about 1.6 dB below the true average noise power.

---

## 2026-12-12: Script 2, step 1. Receive-only check

**Goal:** confirm that connect, configure and capture work, and get a noise baseline.

**Setup:** Pluto Rev. C, firmware v0.39, 1 MSPS, RF bandwidth 1 MHz, RX gain 10 dB.
No tone transmitted. Connected to the RX port: **[fill in: nothing / antenna]**

| Quantity | Result |
|---|---|
| RX and TX LO read-back | 2,439,999,998 Hz on both (2 Hz below the request) |
| Total noise | 0.88 counts RMS (-67.3 dBFS over 1 MHz) |
| DC | 0.01 counts |
| Max abs(I), abs(Q) | 3 counts |

**Conclusion:** the LOs match exactly, so a stationary echo lands at exactly 0 Hz
after mixdown. At this gain the noise is only about one ADC step.

---

## 2026-12-16: Script 2, step 2. TX to RX loopback over cable

**Goal:** see what the radio does to a known signal before using antennas.

**Setup**
- SMA cable from TX to RX: **[fill in: length / type]**
- Inline attenuator: **[fill in: none / dB]**
- LO 2,439,999,998 Hz, tone +100 kHz, 1 MSPS, 262,144 samples per capture
- TX gain setting -40 dB, amplitude 0.5. The TX format is 16-bit (full scale
  2^15), so this is really 1/4 of full scale.

### Single captures

| | RX gain 0 | RX gain 30 |
|---|---|---|
| File (`data/raw/`) | `loopback_20261216_142136` | `loopback_20261216_142454` |
| Tone frequency | 99,999.99 Hz | 99,999.97 Hz |
| Tone level | -56.67 dBFS | -28.06 dBFS |
| DC spike | -34.60 dBc | -59.84 dBc |
| IQ image (-100 kHz) | -22.33 dBc | -29.41 dBc |
| 3rd harmonic (-300 kHz) | -51.91 dBc (noise) | -64.63 dBc |
| Noise per bin | -116.12 dBFS | -115.95 dBFS |
| Level at +100 kHz after `stop_tx` | -114.1 dBFS | -110.2 dBFS |

**Observations**
- The tone came back at +100 kHz, so the I/Q sign is right through the whole chain.
- `stop_tx` works on real hardware: the tone drops to the noise.
- At gain 0 the tone was only 3 counts. 30 dB more gain added 28.6 dB of signal
  and no noise.
- At gain 30 the image improved from -29.4 to -32.2 dBc within one 0.26 s capture.
  Likely the chip's I/Q correction still settling.
- Noise is raised near 0 Hz (about 12 dB over the median, 0.2 to 1.5 kHz from DC).
  This is one reason for the 100 kHz tone offset.

### RX gain sweep 1: laptop Wi-Fi/Bluetooth on

"Error" is the deviation from 1 dB per dB, relative to gain 30. "Peak" is the
largest abs(I) or abs(Q) in counts.

| Gain (dB) | Tone (dBFS) | Error (dB) | Image (dBc) | 3rd harm. (dBc) | Noise (dBFS) | Peak |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | -56.95 | +1.34 | -26.4 | -47.6 | -116.3 | 5 |
| 5 | -51.85 | +1.45 | -29.3 | -60.2 | -115.7 | 8 |
| 10 | -47.36 | +0.94 | -33.2 | -61.9 | -115.3 | 11 |
| 15 | -42.77 | +0.52 | -37.1 | -64.6 | -115.5 | 20 |
| 20 | -37.77 | +0.53 | -40.3 | -66.8 | -112.0 | 40 |
| 25 | -33.12 | +0.17 | -44.4 | -65.4 | -109.1 | 67 |
| 30 | -28.30 | +0.00 | -48.1 | -64.3 | -115.2 | 104 |
| 35 | -22.90 | +0.39 | -45.3 | -64.1 | -110.2 | 193 |
| 40 | -17.92 | +0.37 | -46.8 | -65.0 | -104.6 | 362 |
| 45 | -12.73 | +0.56 | -33.6 | -65.0 | -107.5 | 593 |
| 50 | -8.16 | +0.14 | -42.7 | -62.8 | -104.6 | 908 |
| 55 | -3.02 | +0.28 | -46.6 | -59.9 | -88.9 | 1945 |
| 60 | -0.05 | -1.76 | -21.1 | -19.1 | -93.3 | 2048 (clipped) |

The noise jumps around, and the peaks are higher than the tone alone would give.

### Receive-only check, no tone: laptop Wi-Fi/Bluetooth on

0.5 s per capture, two captures per gain. RMS computed over 1 ms blocks, in counts.

| Gain (dB) | Median RMS | Highest 1 ms RMS | Peak |
|---:|---:|---:|---:|
| 10 | 0.84 / 0.79 | 1.0 / 1.0 | 3 / 3 |
| 30 | 0.74 / 0.70 | 4.7 / 5.1 | 12 / 13 |
| 40 | 1.05 / 1.13 | 11.4 / 8.0 | 52 / 27 |
| 50 | 2.19 / 2.19 | 28.9 / 47.3 | 112 / 150 |
| 55 | 4.06 / 4.20 | 80.8 / 90.7 | 225 / 303 |

Short bursts reach the receiver with no tone playing.

### RX gain sweep 2: laptop Wi-Fi/Bluetooth off

**[confirm: were both Wi-Fi and Bluetooth off for this run?]**

| Gain (dB) | Tone (dBFS) | Error (dB) | Image (dBc) | 3rd harm. (dBc) | Noise (dBFS) | Peak | Tone - noise (dB) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | -57.23 | +0.98 | -36.8 | -51.6 | -116.5 | 5 | 59.3 |
| 5 | -52.23 | +0.98 | -33.3 | -60.8 | -116.0 | 7 | 63.8 |
| 10 | -47.24 | +0.97 | -35.6 | -64.3 | -115.4 | 11 | 68.2 |
| 15 | -42.42 | +0.79 | -33.1 | -59.1 | -115.6 | 18 | 73.2 |
| 20 | -37.66 | +0.55 | -44.0 | -66.0 | -114.1 | 30 | 76.4 |
| 25 | -33.09 | +0.12 | -42.0 | -69.5 | -114.6 | 48 | 81.5 |
| 30 | -28.21 | +0.00 | -52.7 | -66.7 | -116.0 | 81 | 87.8 |
| 35 | -22.86 | +0.35 | -44.6 | -62.1 | -114.6 | 153 | 91.7 |
| 40 | -18.12 | +0.09 | -52.5 | -63.6 | -110.1 | 258 | 92.0 |
| 45 | -12.69 | +0.52 | -48.9 | -62.0 | -107.9 | 480 | 95.2 |
| 50 | -8.09 | +0.12 | -43.0 | -66.5 | -104.5 | 818 | 96.4 |
| 55 | -3.05 | +0.16 | -68.7 | -73.8 | -98.1 | 1453 | 95.1 |
| 60 | -0.22 | -2.01 | -16.9 | -19.8 | -82.5 | 2048 (clipped) | n/a |

The peaks now match the tone amplitude, and the noise rises steadily from gain 30.

### Conclusions
1. **Linear** within 0.6 dB from gain 20 to 55 in both sweeps. Gains 0 to 10 read
   about 1 dB high, repeatably.
2. **Clips** between gain 55 and 60 for this signal. The sign is the 3rd harmonic
   jumping to about -20 dBc.
3. **Best RX gain is 45 to 50.** Tone minus noise stops improving there. Use less
   if antenna leakage gets close to clipping.
4. **The laptop's radios were probably the main interference source.** Based on one
   sweep each way, and it does not separate Wi-Fi from Bluetooth.
5. DC, image and harmonics do not limit the radar: after mixdown they fall at
   multiples of 100 kHz, where the decimator rejects them (-139 dB measured at
   -100 and -200 kHz in Script 1).

### Open questions
- What causes the small lines (about -65 to -75 dBc) at other multiples of 100 kHz?
- How long does the I/Q correction need to settle?

### For Script 3
- Turn off laptop Wi-Fi and Bluetooth before every capture.
- Scan 2.400 to 2.4835 GHz receive-only to pick a quiet carrier frequency.

**My own notes:** **[fill in]**

---

## 2026-12-17: Script 3, piece 1. Receive-only band scan (`scripts/band_scan.py`)

**Goal:** find a carrier in the ISM band with no other transmitters nearby, so they
don't show up as fake Doppler targets.

**Setup**
- Stock Pluto antenna on RX: **[fill in: model / rated bands from the label]**
- Nothing transmitted (no `start_tone`). RX gain 40 dB, 1 MSPS, RF bandwidth 1 MHz.
- 2.405 to 2.475 GHz in 5 MHz steps (15 points). The top is 2.475 so that
  fc + 100 kHz tone + 500 kHz half-bandwidth stays below 2.4835 GHz.
- Per frequency: 500,000 samples (0.5 s), RMS over 1 ms blocks (1000 samples, mean
  removed). "Typical" = median of the 500 block RMS values, "burst" = 95th
  percentile, "gap" = burst - typical.
- Laptop Wi-Fi / Bluetooth: **[fill in: on / off]**. Time of day: **[fill in]**

### First scan, sorted by burst level

| fc (GHz) | Typical (dBFS) | Burst (dBFS) | Gap (dB) |
|---:|---:|---:|---:|
| 2.475 | -66.3 | -65.3 | 1.0 |
| 2.405 | -66.0 | -65.1 | 0.9 |
| 2.445 | -66.2 | -64.9 | 1.3 |
| 2.410 | -65.7 | -63.9 | 1.8 |
| 2.415 | -65.7 | -63.3 | 2.4 |
| 2.450 | -66.2 | -61.4 | 4.9 |
| 2.420 | -65.1 | -58.8 | 6.3 |
| 2.425 | -65.2 | -54.4 | 10.7 |
| 2.440 | -65.4 | -52.7 | 12.6 |
| 2.435 | -65.8 | -50.7 | 15.1 |
| 2.470 | **-49.1** | -48.3 | 0.9 |
| 2.455 | -65.4 | -47.3 | 18.2 |
| 2.465 | -66.0 | -46.6 | 19.4 |
| 2.430 | -66.0 | -45.7 | 20.3 |
| 2.460 | -65.2 | -40.8 | 24.4 |

### Repeat scans
Repeated **[fill in: how many times, when]**. 2.475 GHz stayed among the quietest.
**[fill in: anything that changed]**

### Observations
- **Wi-Fi channel 6** (2.427 to 2.447 GHz) and **channel 11** (2.452 to 2.472 GHz)
  are busy: gaps of 10 to 24 dB. Channel 1 (2.402 to 2.422 GHz) was mostly idle.
- Wi-Fi only raises the burst level; the typical level stays at the floor because
  the packets are short.
- **2.470 GHz has a continuous signal**, about 17 dB above the floor with a gap of
  only 0.9 dB. A small gap does not mean quiet: check the typical level too. Source
  unknown (a nearby device, or a Pluto spur at that tuning). Not seen at 2.475 GHz.
- The quiet floor at gain 40 is **-66 dBFS** (about 1 count RMS), almost the same as
  the -67.3 dBFS baseline at gain 10. Correction: I expected about -47 dBFS (noise
  rising 1 dB per dB of gain). The loopback sweep already showed why not: the noise
  per bin stays flat up to about gain 35 to 40, so below that the floor is set by
  the ADC, not the analog front end.

### Decision
- **Carrier: fc = 2.475 GHz** (`config.fc = 2.475e9`). It sits above Wi-Fi channel
  11 (channels 12 and 13 are rarely used in the US), and the tone at 2.4751 GHz is
  inside the ISM band.
- Doppler scale at 2.475 GHz: lambda = 0.1211 m, so **16.51 Hz per m/s** (was 16.28
  at 2.44 GHz).
- Backups: 2.405 GHz (inside Wi-Fi channel 1's span, idle for now) and 2.445 GHz
  (at the edge of channel 6).

### Open questions
- What is the continuous signal at 2.470 GHz? Check whether it is narrow (a spur or
  a CW device) or wide (video or a data link) with a spectrum at that tuning.
- The stock antennas are probably not designed for 2.4 GHz. Fine for hand waving at
  arm's length; revisit for Script 7 (a walking person at several metres).

**My own notes:** **[fill in]**

---

## 2026-12-20: Script 3, pieces 2 and 3. First over-the-air Doppler

**Goal:** transmit the tone through an antenna, record 10 s while moving a hand,
and see the hand in a spectrogram. Check the sign of the velocity.

**Setup**
- Stock Pluto antennas on TX and RX, about 2 cm apart on the Pluto.
- fc = 2.475 GHz (LO read-back exactly 2,475,000,000 Hz on both, so no 2 Hz offset
  at this tuning). Tone +100 kHz, amplitude 0.5, TX -40 dB, RX gain 40 dB, 1 MSPS.
- 10 s per take, saved as complex64 (80 MB) + JSON in `data/raw/`.
- Processing (`scripts/plot_capture.py`): mixdown by 100 kHz, decimate to 2 kSPS,
  drop 20 samples at **both** ends (filter start-up and tail), block-mean clutter
  removal, spectrogram 512 / 64 (3.9 Hz bins, 32 ms hop).

### Takes

"Clutter" = the 0 Hz component after decimation, before clutter removal, in 0.5 s
chunks. "Residual" = RMS after clutter removal (2 kSPS). Noise alone in 2 kHz would
be about 0.045 counts.

| Label | File (`data/raw/capture_...`) | Capture time | Level during TX | Peak | Clutter amplitude, phase span | Residual |
|---|---|---:|---:|---:|---|---:|
| still (fell over) | deleted | 10.39 s | -56.1 dBFS | 18 | phase jumped ~35° at 5.5 s | 0.79 counts |
| wave50cm, slow | deleted | 10.38 s | -55.6 dBFS | 30 | steady | 0.155 counts |
| still | `still_20261220_185802` | 10.41 s | -55.8 dBFS | 38 | 3.08-3.21, 2° | 0.071 counts |
| wave50cm | `wave50cm_20261220_194601` | 10.39 s | -55.6 dBFS | 38 | 3.14-3.30, 3° | 0.173 counts |
| toward_then_away | `toward_then_away_20261220_200714` | 10.41 s | -55.5 dBFS | 46 | 2.91-3.38, 10° | 0.239 counts |

After TX off: -65.7 to -66.1 dBFS on every take (the floor), so `stop_tx` worked
each time. Figures: `figures/capture_wave50cm_20261220_194601_spectrogram.png`,
`figures/capture_toward_then_away_20261220_200714_spectrogram.png`.

### Observations
- **The leakage is small:** about 3.2 counts (-56 dBFS), 10 dB over the 1 MHz
  floor, peak under 50 counts. Plenty of headroom at RX gain 40. In the spectrogram
  it is about 63 dB above the noise per bin (processing gain of a 3.9 Hz bin vs.
  1 MHz, about 54 dB), so the total RMS level is not a measure of usable signal.
- **Capture time is about 10.4 s for 10 s** (expected about 10.2 s with the flush).
  About 0.2 s of extra overhead, consistent across takes. Script 4 checks for drops.
- **First still take: the setup fell over** about halfway. The clutter phase
  jumped about 35° and the residual was 5× higher. The clutter phase in 0.5 s
  chunks is a good "did anything move" check: steady within a few degrees when
  nothing moves.
- **Slow wave (first take):** only ±5-10 Hz (0.3-0.6 m/s), overlapping the ±4 Hz
  guard. The known slow-target limitation from Script 1, now seen on real data.
- **Faster wave:** about 10 cycles, roughly one every 0.9 s, ±15-25 Hz (±0.9-1.5 m/s),
  well clear of the guard. One-sided at each moment (complex I/Q keeps the
  direction); no visible mirror image. Sawtooth shape: fast swing to +, slower
  sweep down through 0 to -.
- **Faint interference burst** in a wave take at t ≈ 1.9 s: a vertical line across
  all frequencies, matching the raw peak at 1.86 s. Mostly rejected by the decimator.

### Sign test (`toward_then_away`)
Hand at about 60 cm: one push toward the antennas, hold, one pull away.

| Time | Spectrogram | Motion |
|---|---|---|
| ≈ 1.5 s | up to about **+50 Hz** (≈ +3 m/s), back to 0 | push toward |
| 1.7-4.3 s | still; brighter 0 Hz line | hold |
| ≈ 4.3 s | down to about **-65 to -75 Hz** (≈ -4 to -4.5 m/s) | pull away |

**Result: approaching = positive Doppler, as `doppler_to_velocity` assumes.**
Verified on hardware. (Script 5 checks it again with known synthetic offsets.)

- **Brighter 0 Hz line during the hold:** the hand held close is a strong stationary
  reflector, so the clutter differs between the hold and the rest. One mean for
  the whole take fits neither (clutter amplitude varied 2.91-3.38, phase 10°). The
  same effect as the fall, smaller. Second real case for a `"highpass"` clutter
  method (Script 6).
- Small events at about 5.1 s (+25 Hz streak, likely a small movement) and 8.1 s
  (thin vertical line, about -80 to +40 Hz: sudden, burst-like).
  **[fill in: anything happen at about 8 s?]**

### Detection threshold is needed
`peak_freq` always returns a frequency, even in frames with nothing moving. Frames
whose "peak" landed beyond ±60 Hz (noise, not the hand):

| Take | Frames beyond ±60 Hz |
|---|---:|
| still | 220 / 305 |
| toward_then_away | 139 / 305 (most of it is at rest) |
| wave50cm | 11 / 305 (the turnarounds) |

Noise picks read up to about ±500 Hz (±30 m/s). A velocity track needs "no target"
when the peak is not far enough above the noise.

### Conclusions
1. Over-the-air CW Doppler works with the stock antennas at arm's length; the hand
   echo reaches about -12 dB re 1 count per bin against a noise level of about
   -53 dB.
2. Sign convention verified: approaching = positive.
3. Limits seen on real data: block-mean clutter removal fails when the clutter
   changes during a take; slow motion (< about 0.3 m/s) is lost in the guard;
   `peak_freq` needs a detection threshold.

### Open questions
- Why is the capture time about 0.2 s over the expected 10.2 s?
- What was the event at about 8.1 s in `toward_then_away`?

**My own notes:** **[fill in]**
