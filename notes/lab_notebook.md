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
  method (Script 6). *Corrected 2026-12-27: a high-pass is not needed, see the
  Script 6 entry.*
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

---

## 2026-12-20: Script 3, piece 4. Velocity track with a detection threshold

**Goal:** turn each spectrogram frame into one number, the radial velocity of the
strongest moving target, or "no target" when nothing is moving.

**Method** (`velocity_track` in `scripts/plot_capture.py`), per frame (512 samples
= 0.256 s, a new frame every 64 samples = 32 ms):
1. Keep only ±150 Hz (±9 m/s, faster than a hand); every extra noise bin is one
   more chance of a false alarm.
2. `peak_freq` (±4 Hz guard, parabolic interpolation).
3. **Detection:** the peak's level must be at least **15 dB above the median** of
   the frame. The median is the noise level; the target occupies only a few of
   the about 77 bins, so it does not move the median.
4. Detected: `doppler_to_velocity(f_d, settings["rx_lo"])`. Not detected: NaN
   ("no measurement", not 0 m/s; plots leave a gap, `np.nan*` functions skip it).

### Choosing the threshold
Peak minus median, in dB, over the 305 frames of each take:

| Take | Median frame | 90th percentile | Max | Detected at 10 / 12 / **15** / 20 dB |
|---|---:|---:|---:|---|
| still | 7.7 | 10.2 | 29.6 | 38 / 20 / **17** / 13 |
| wave50cm | 33.6 | 39.6 | 44.2 | 269 / 265 / **260** / 255 |
| toward_then_away | 7.5 | 25.3 | 40.8 | 75 / 57 / **51** / 42 |

- In a frame with only noise, the strongest of about 77 bins sits about 8 dB above
  the median (exponential power per bin: about ln(77) = 4.3 times the mean, and
  the median is 1.6 dB below the mean). The still take's typical frame, 7.7 dB,
  matches. 15 dB leaves a margin over that; the hand reaches 30 to 40 dB.

### Results
Figures: `figures/capture_<take>_results.png` (spectrogram on top, velocity below,
same time axis and the same ±6 m/s range).

| Take | Detected frames | Velocity | Notes |
|---|---:|---|---|
| still | 17 / 305 | -0.75 to +0.35 m/s | in two clusters: 0 to 0.7 s, and about 5 s |
| wave50cm | 260 / 305 | -1.16 to +1.16 m/s | near-sinusoidal, one cycle about every 0.9 s |
| toward_then_away | 51 / 305 | +2.36 (push) to -1.36 m/s (pull) | **none during the hold** (2 to 4.2 s) |

### Observations
- **The 17 still detections are clutter, not noise.** All are within ±13 Hz, at
  the moments where the 0 Hz line brightens (the clutter settling at the start)
  or bumps (about 5 s). A wider guard (8 or 10 Hz) still leaves 9. They should go
  with a `"highpass"` clutter removal (Script 6). *Corrected 2026-12-27: tested,
  and they do not; see the Script 6 entry.* Same effect in
  `toward_then_away` from 4.8 to 6 s: scattered dots within ±0.8 m/s after the
  hold, where the clutter differs from the 10 s average.
- **The wave track has gaps at each zero crossing:** while the hand reverses, its
  echo sits inside the ±4 Hz guard. The known slow-target limit.
- **The track reads lower than the edges of the streaks.** Push: track +2.36 m/s,
  streak edge about +3 m/s. Pull: track -1.36 m/s, streak edge about -4.5 m/s.
  `peak_freq` follows the strongest reflector (palm, forearm), while the edge of
  the streak is the fastest part (fingertips), which reflects less. This spread
  of velocities from one body is micro-Doppler. For Script 7, decide which
  "velocity" is compared with the reference (strongest peak, centroid, or edge).
- **Neighbouring points are not independent.** Frames overlap by 87.5% (448 of
  512 samples), so about 8 consecutive points share most of their data: 305
  points per 10 s are about 40 independent measurements. This matters for the
  confidence of the bias and RMSE in Script 7.

### Conclusions
1. The detection threshold works: no noise detections in any take, and nothing
   detected while the hand is held still.
2. The remaining false detections are clutter residue near 0 Hz (below 0.8 m/s).
   They limit the smallest speed that can be trusted until the clutter removal
   can follow changes.
3. Script 3 is complete: band scan, transmit and record, spectrogram, velocity
   track, with the sign verified on hardware.

### Open questions
- Should the noise level come from the median of ±150 Hz, or from a band away
  from the target and the 0 Hz line? Check how the detection count changes with
  `f_max`.
- Which velocity definition will the reference measure best (Script 7)?

**My own notes:** **[fill in]**

---

## 2026-12-26: Script 4. Dropped-sample check from rx() timing (`scripts/stream_test.py`)

**Goal:** find out whether samples are lost between `rx()` calls, in a plain
capture and with processing between calls (as Script 6 will have), and explain
the extra ~0.18 s in `capture.py`'s timing.

**Why it matters:** the Pluto samples at 1 MSPS whatever Python is doing. If
Python asks for buffers too slowly, the queue on the Pluto fills and new samples
are thrown away. The joined array still looks continuous, but time has jumped:
a phase jump (smear or fake streak in the spectrogram) and a wrong time axis
(`t = n / fs`) for the comparison with the reference.

**Setup:** receive-only (no `start_tone`), RX gain 40, 1 MSPS, `ip:192.168.2.1`,
buffer 65,536 samples (65.5 ms of signal per `rx()`). Laptop Wi-Fi/Bluetooth:
**[fill in: on / off]**.

**Method:** for each simulated work load, `rx_destroy_buffer()` (fresh start, empty
queue), then 153 `rx()` calls (10 s of signal), each followed by
`time.sleep(work)` to stand in for processing. Per-call time and total wall time
measured with `time.perf_counter()`.
- startup = first call minus one buffer period (buffer creation).
- excess = total - 153 × 65.5 ms - startup - work (the last sleep). Time when
  samples were produced but not received. An upper estimate of samples lost:
  it also counts buffers still waiting in the queue.
- keeping up = excess under one buffer period.

### Results

| Work | Startup | Mean call | Min call | Excess | Keeping up |
|---:|---:|---:|---:|---:|---|
| 0 ms | 36 ms | 65.5 ms | 57.0 ms | +0.001 s | yes |
| 30 ms | 34 ms | 34.9 ms | 20.1 ms | -0.000 s | yes |
| 50 ms | 23 ms | 16.7 ms | 14.3 ms | +0.238 s | no |
| 60 ms | 44 ms | 16.4 ms | 13.8 ms | +1.730 s | no |
| 70 ms | 40 ms | 16.6 ms | 13.7 ms | +3.267 s | no |
| 100 ms | 43 ms | 16.4 ms | 13.9 ms | +7.803 s | no |

### Observations
- **Plain capture keeps up:** at work 0 each call waits exactly one buffer period
  (65.5 ms) and there is no excess. The Script 3 recordings have no dropped
  samples, as far as timing can show.
- **Each `rx()` costs about 16.5 ms of transfer** (256 KB over the USB network
  link, about 16 MB/s). Calls never return faster than about 14 ms, even when far
  behind, and the transfer does not overlap with the processing. So each buffer
  costs work + 16.5 ms, which must fit in 65.5 ms:

  | Work | Behind per call (work + 16.5 - 65.5 ms) | × 153 calls | Measured excess |
  |---:|---:|---:|---:|
  | 50 ms | 1.0 ms | 0.15 s | 0.24 s |
  | 60 ms | 10.9 ms | 1.67 s | 1.73 s |
  | 70 ms | 21.1 ms | 3.23 s | 3.27 s |
  | 100 ms | 50.9 ms | 7.79 s | 7.80 s |

  The model matches the measurements from 60 ms up.
- **Processing budget: about 49 ms per 65,536-sample buffer** (65.5 - 16.5), not
  the 65.5 ms I first predicted. A bigger buffer does not help: the transfer
  grows with it, so the budget stays at about 75% of the buffer period.
- **50 ms is at the edge:** an excess of 0.24 s is about 3.6 buffers, roughly the
  size of the queue, so it was falling behind but may not have lost samples yet.
  From 60 ms up, the excess is far beyond any queue: samples were lost. Which
  ones exactly would need the tone-phase test (transmits).
- **The 0.18 s in `capture.py` is not dropped samples.** Startup is only 23 to
  44 ms (36 ms at work 0). The rest is `capture()`'s own work after the last
  `rx()`, timed offline on arrays of the same size: concatenate + trim +
  `astype(complex128)` about 66 ms, clipping check about 66 ms. 36 + 132 ≈ 170 ms,
  which matches the 0.17 to 0.19 s measured.
- **A "fast call" counter does not work on real hardware.** It was designed on a
  fake device whose calls returned in 0.1 ms when a buffer was waiting; the real
  Pluto never returns faster than about 14 ms because of the transfer. It stayed
  at 0 even 7.8 s behind. Use the excess, not the call duration.

### Conclusions
1. No samples are lost in a plain capture loop.
2. Script 6 must keep its processing under about 49 ms per buffer; aim for 30 to
   35 ms to leave margin for plotting and Windows hiccups.
3. To get the full 65.5 ms back: read buffers in a separate thread (it only calls
   `rx()` and puts buffers in a queue) and process in the main thread, so the
   transfer overlaps with the processing. To check in Script 6.
4. The DSP chain uses about 2 ms of that budget (see below).

### DSP timing per buffer (`scripts/dsp_timing.py`, offline)
Each step timed 50 times on one 65,536-sample complex128 buffer (random data:
content does not matter for timing). Per buffer, Script 6 runs mixdown and
decimate once, and spectrum_db + peak_freq about 2.05 times (131 new samples at
2 kSPS, one spectrum per hop of 64).

| Step | Median | Max |
|---|---:|---:|
| mixdown (65,536 samples) | 1.84 ms | 3.26 ms |
| decimate (65,536 → 131) | 0.28 ms | 0.47 ms |
| spectrum_db (512 points) | 0.05 ms | 0.33 ms |
| peak_freq | < 0.01 ms | 0.05 ms |

**Total ≈ 2.2 ms per buffer (median), about 4 ms worst case: about 4-5% of the
49 ms budget.**
- `mixdown` is the most expensive step: one complex exponential (a sine and a
  cosine) per input sample.
- `decimate` is cheap because `upfirdn` is polyphase: it computes only the
  outputs it keeps (about 0.4 M multiply-adds over the three stages: 6,554 × 53,
  655 × 63, 131 × 85).
- The DSP is not the bottleneck; plotting in Script 6 will be (about 45 ms left
  per buffer). Not worth optimizing `mixdown`.
- The stateful decimator Script 6 needs must not filter at the full rate and
  then discard (e.g. `lfilter` then keep every Mth sample): that computes all
  outputs, about 10× the stage-1 work. Time it with `dsp_timing.py`.

### Open questions
- How long does pyqtgraph take to update the plots per buffer (Script 6)?
- How many buffers does the Pluto queue hold (where exactly do losses start)?
- Optional: confirm a drop directly with the tone-phase test (loopback, transmits).

**My own notes:** **[fill in]**

---

## 2026-12-27: Script 5. Synthetic Doppler over cable (`scripts/synthetic_doppler.py`)

**Goal:** give the radar chain a "target" whose Doppler shift is known exactly, and
measure the bias, spread and sign of its velocity estimate.

**Method:** transmit at 100 kHz + Δ and still mix down by 100 kHz. The tone lands at
Δ Hz, just as an echo with f_d = Δ would. TX and RX share one clock, so Δ is exact
and any error comes from the radio or the DSP. Processing is the Script 3 chain
(`to_baseband`, `spectrogram_db`, `velocity_track`), not a separate copy.

**Setup**
- SMA cable from TX to RX, antennas off: **[fill in: cable length / attenuator]**
- fc = 2.475 GHz, TX -40 dB, amplitude 0.5, RX gain 30 dB, 1 MSPS, 2 s per Δ
  (55 spectrogram frames)
- TX buffer 200,000 samples: the shortest that holds whole cycles for every Δ
  (100,005 Hz needs a multiple of 200,000). A seam jump would put false lines
  every fs/N = 5 Hz.

### Results

| Δ (Hz) | Detected | Median f_d (Hz) | Bias (Hz) | Std (Hz) | Median v (m/s) | True v (m/s) |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 7/55 | +2.435 | n/a | 7.8438 | +0.147 | 0.000 |
| +5 | 55/55 | +5.276 | +0.276 | 0.0043 | +0.320 | +0.303 |
| -5 | 55/55 | -5.276 | -0.276 | 0.0045 | -0.320 | -0.303 |
| +25 | 55/55 | +25.047 | +0.047 | 0.0022 | +1.517 | +1.514 |
| -25 | 55/55 | -25.047 | -0.047 | 0.0023 | -1.517 | -1.514 |
| +100 | 55/55 | +99.952 | -0.048 | 0.0020 | +6.054 | +6.056 |
| -100 | 55/55 | -99.953 | +0.047 | 0.0023 | -6.054 | -6.056 |

### Observations
- **Sign:** right at all six nonzero offsets (+Δ gives +v, approaching).
- **Bias at ±25 and ±100 Hz:** 0.047 Hz, about 3 mm/s. A simulated cable (tone plus
  noise, no radio effects) gives the same bias, so it comes from the parabolic
  interpolation, not from the radio. It depends on where the tone falls between bins.
- **Bias at ±5 Hz:** 0.276 Hz, about 17 mm/s or 5.5%. 5 Hz is 1.28 bins, so its
  strongest bin (3.9 Hz) is masked by the ±4 Hz guard, and `peak_freq`
  extrapolates from the next one (7.8 Hz).
- **Spread:** about 0.002 Hz (0.1 mm/s) at ±25 and ±100 Hz, for a strong tone.

### False detections at Δ = 0
Checked on a second Δ = 0 capture (`data/raw/synth_delta0.npy`, 5/55 detected):
- All 5 are neighbouring frames (centers 0.48 to 0.61 s) around **one event at about
  0.52 s: the tone's phase moved by about 0.3° for roughly 10 ms.** Bridging over that
  section leaves 1 detection.
- Cause unknown. No wideband burst at that moment. Possible: a knock to the cable or
  desk, or a synthesizer glitch.
- The level also settles by 0.4% in the first 0.3 s after TX starts, but there are no
  false detections there, so waiting after `start_tone` would not help.
- The 5 frames read -1, +4, -12, +12, -12 Hz. A real target cannot jump like that
  every 32 ms, so a frame-to-frame smoothness check would reject them. A high-pass
  clutter filter would not: a sudden blip spreads over many frequencies.
- The tone here is 73 counts; the antenna leakage was about 3.2. The same blip over
  the air would be about 27 dB weaker, probably below the threshold.

### Tone-phase drop test (open since Script 4)
The same capture answers it. One lost 65,536-sample buffer would shift the phase of a
100 kHz tone by 216°. The largest step between baseband samples was 0.33°, so this 2 s
capture lost no buffers. This agrees with the timing test.

### Conclusions
1. The chain measures a known Doppler shift to within 0.05 Hz (3 mm/s) away from the
   guard band, with the right sign.
2. Near the guard band (0.3 m/s) the bias grows to about 17 mm/s.
3. **Limits of this test:** one strong, clean tone. It says nothing about weak echoes,
   a body with parts moving at different speeds, or motion not straight at the
   antennas. Those need the reference comparison in Script 7.

### For the error budget (Script 7)

| Source | Size |
|---|---|
| Interpolation bias, away from the guard | about 3 mm/s |
| Bias next to the guard (0.3 m/s) | about 17 mm/s |
| Jitter from the radio, strong tone | about 0.1 mm/s |

### Open questions
- What caused the 0.3° phase blip, and how often does it happen?
- How much does the spread grow for an echo as weak as a real target?

**My own notes:** **[fill in]**

---

## 2026-12-27: Script 6, offline preparation. Clutter removal and detection

**Goal:** choose a clutter removal and a detection rule that work live, one frame at
a time. Tested offline on the Script 3 recordings; nothing transmitted.

### Correction: a high-pass filter does not fix the false detections
The Script 3 entries say a high-pass clutter filter should remove the false
detections near 0 Hz. Tested, with the Script 3 detection rule (strongest bin
outside ±4 Hz, 15 dB above the median):

| Clutter removal | still | toward_then_away | of which during the hold |
|---|---:|---:|---:|
| Mean of the whole recording (Script 3) | 17/305 | 51/305 | 0 |
| High-pass, 2nd order, 1 Hz | 15/305 | 102/305 | 18 |
| Mean of each 512-sample frame | 20/305 | 107/305 | 25 |

**Real cause:** the detection rule. The leftover clutter line is wider than the guard,
so the strongest bin outside the guard is often only the slope of that line, not a
peak of its own.

### Fix: only accept true peaks
Of the bins that are higher than both neighbours, take the strongest one outside the
guard. With the mean of each frame removed (prototype results):

| Take | Strongest bin (Script 3 rule) | Strongest bin, rejected if not a peak | Strongest true peak |
|---|---:|---:|---:|
| still | 20/305 | 0/305 | **0/305** |
| wave50cm | 278/305 | 185/305 | **187/305** |
| toward_then_away, hold | 25 | 0 | **0** |
| toward_then_away, pull (4.15 to 4.65 s) | not counted | 4, down to -0.49 m/s | **10, down to -3.46 m/s** |

- Checking the strongest bin afterwards is not enough: during the pull the clutter
  slope is stronger than the hand, so the whole frame was thrown away. Searching
  among true peaks finds the hand behind it.
- 0 false alarms in 6,243 frames of simulated noise.

### The cost: a minimum speed
Simulated steady tone next to strong clutter:

| Tone | Speed | Detected | Error |
|---:|---:|---:|---:|
| 6.0 Hz | 0.36 m/s | 0% | n/a |
| 6.25 Hz | 0.38 m/s | about 92% | -0.33 Hz |
| 6.5 Hz | 0.39 m/s | 100% | -0.3 Hz |
| 8 Hz | 0.48 m/s | 100% | +0.05 Hz |

**Speeds below about 0.4 m/s read as "no target".** The Script 3 rule did report them,
but with a 5.5% error at 0.3 m/s (Script 5) and false detections. Most of the wave
frames lost here are the hand reversing.

### Decisions
1. Script 6 subtracts the mean of each frame: `remove_clutter(frame, "mean")`. It
   needs no memory between buffers. No high-pass filter.
2. New `dsp.detect_doppler` with the true-peak rule. `velocity_track` stays as it is, so
   the Script 3 and 5 results can be reproduced.
3. `dsp.StreamDecimator`: zero difference from `decimate` when run buffer by buffer
   (random data, odd buffer sizes, and the `wave50cm` recording); about 0.6 ms per buffer.

### For the error budget (Script 7)
- Minimum detectable speed about 0.4 m/s; error up to about 0.33 Hz (20 mm/s) just
  above it.

**My own notes:** **[fill in]**

---

## 2026-12-27: Script 6. First live run (`scripts/live_radar.py`)

**Goal:** show the spectrum, spectrogram and signed velocity in real time.

**Setup**
- Antennas on TX and RX: **[fill in: stock Pluto antennas? distance to the hand]**
- fc = 2.475 GHz, tone +100 kHz, TX -40 dB, RX gain 40 dB, 1 MSPS
- Laptop Wi-Fi / Bluetooth: **[fill in: on / off]**. Run time: **[fill in]**

**How it works**
- A **reader thread** only calls `rx()` and puts buffers in a queue (10 buffers at most).
  If the queue is full, the lost buffer is counted, not hidden.
- Every 20 ms, a timer in the main thread takes the waiting buffers, processes them
  (`LiveProcessor`: mixdown, `StreamDecimator`, mean of each frame removed, spectrum,
  `detect_doppler`) and redraws the window (`LiveWindow`, last 9.6 s).
- Closing the window, Ctrl-C, or any error stops the reader first and then TX.

### Offline checks before transmitting
- Replaying the Script 3 recordings buffer by buffer gives exactly the same spectra
  as processing them whole. Detections: still 0/305, wave50cm 186/305,
  toward_then_away 33/305.
- Reader thread on a simulated Pluto (16.5 ms transfer per buffer, 60 buffers):

  | Work per buffer | Lost without the thread | Lost with the thread |
  |---:|---:|---:|
  | 40 ms | 0 | 0 |
  | 55 ms | 4 | 0 |
  | 80 ms | 26 | 5 (counted) |

- Processing takes about 3 ms per buffer and drawing about 4 ms (drawing measured
  without a real screen).
- TX is off at the end when the window is closed, on Ctrl-C, and when `start_tone`,
  the reader or the drawing fails (simulated). In simulation, earlier drafts
  kept transmitting after Ctrl-C and after a reader error; both were fixed before
  the first live run.

### Live results

| Check | Result |
|---|---|
| Buffers dropped | 0 |
| Push toward / pull away | positive / negative |
| Staying still | "no target" |
| Delay | keeps up, does not fall behind |

Figure: `figures/live_radar.png` (waving a hand, about 2 to 3 waves per second).

### Observations
- The hand appears as a zigzag in the spectrogram, reaching about ±30 Hz (1.8 m/s),
  while most velocity dots sit near ±0.5 m/s. Two effects:
  1. **Frame length.** A frame covers 0.256 s, more than half of one wave, and blends
     different speeds. Simulated point target with a peak speed of 1.5 m/s:

     | Waves per second | 0.256 s frame reads | 0.128 s frame reads |
     |---:|---:|---:|
     | 0.5 | 1.45 m/s | 1.46 m/s |
     | 1.1 | 1.42 m/s | 1.45 m/s |
     | 2.5 | 1.30 m/s | 1.40 m/s |

  2. **Strongest reflector, not the fastest** (likely; not checked, the live samples are
     not saved). The palm or forearm moves more slowly than the fingertips.
- "No target" while the hand reverses is expected: no clear peak outside the guard.

### Conclusions
1. Live spectrum, spectrogram and signed velocity work, with no lost buffers.
2. For Script 7, use a target that moves as one solid piece and does not reverse
   quickly (a flat board, or a person walking steadily), not a waving hand.

### Open questions
- Does the Pluto stop transmitting if the program is killed and `stop_tx` never runs?
  Not tested. Until then: unplug the USB cable in that case.
- Does the reader thread give back the full 65.5 ms on the real Pluto? Only simulated;
  the live load is far below the limit either way.

**My own notes:** **[fill in]**

---

## 2026-12-27: Script 7. Radar speed vs. video (`scripts/validate.py`)

**Goal:** measure how accurate the radar's speed is, against an independent measurement
of the same motion. Targets from the README: bias < 0.05 m/s, RMSE < 0.1 m/s.

### Setup
- **Target:** corner reflector (cardboard box corner lined with foil) hung on two
  floss lines in a doorway, swinging toward and away from the antennas.
- **Radar:** antennas about 112 cm from the reflector's back corner and level with it.
  Pluto on a cardboard box on a music stand. fc = 2.475 GHz, TX -40 dB, RX gain 40 dB,
  10 s per take. Antennas: **[fill in: stock? both upright?]**
- **Video:** iPhone 15 Pro Max on a chair under the reflector, selfie camera, filming
  straight up. pendulum2 at 30 fps, pendulum3 and pendulum4 at 60 fps, both 4K.
- **Takes:** pendulum1 was a test (released too early, weak echo, movement at the end)
  and has no usable video. pendulum2, 3 and 4 are all used; none was left out for
  looking worse.

### Method
1. The back corner, where the three foil sides meet, was clicked by hand in Tracker:
   20 points per second (15 for pendulum2). Frames where it was out of view were
   skipped, not guessed. Click scatter about 2 to 3 mm.
2. **Scale:** 18 pixels per cm in the half-size clips (`PX_PER_M = 1800`), from a video
   of two marks 42.5 cm apart held 76 cm above the chair, the corner's height.
   Uncertainty about 2%: the ceiling vent appears 3 to 4% larger in that video than
   in the pendulum videos.
3. Video speed: Savitzky-Golay slope (9 points, order 3), separately between gaps.
   Chosen on a simulated pendulum (within 0.1%); 7 points, order 2 read 3 to 5% low.
4. Radar speed: `LiveProcessor`, the same code as the live radar, with times corrected
   for the filter delay (4.5 ms).
5. **Only one value is fitted per take:** the shift between the two clocks, chosen for the
   smallest RMSE. This makes the RMSE slightly optimistic. The scale, the takes and the
   smoothing were fixed before the final numbers.

### Results

| Take | Shift (s) | Readings | Bias (m/s) | RMSE (m/s) | Median error (m/s) | Speed ratio (radar / video) |
|---|---:|---:|---:|---:|---:|---:|
| pendulum2 | 2.16 | 39 | +0.014 | 0.110 | 0.059 | 0.95 |
| pendulum3 | 2.62 | 66 | +0.000 | 0.185 | 0.088 | 0.83 |
| pendulum4 | 3.48 | 54 | -0.003 | 0.127 | 0.085 | 0.94 |
| **All** | | **159** | **+0.002** | **0.151** | 0.079 | 0.90 |

- **Bias: pass** (< 0.05 m/s).
- **RMSE: fail** (< 0.1 m/s), in every take.

Figure: `figures/validation.png`. Numbers: `data/reference/validation_results.json`.

### Observations
- **The low bias hides a speed error.** Errors on the way in and on the way out cancel.
  Overall the radar reads about 10% low.
- **Most of the error is in the first full swing**, the fastest one (looked up after
  seeing the results, so this is an observation, not a result):

  | Part | Readings | RMSE (m/s) |
  |---|---:|---:|
  | First full swing | 77 | 0.207 |
  | Everything after it | 82 | 0.063 |

  The worst 10% of the readings make up 56% of the squared error.
- The radar's first swings have double humps the video does not have, clearest in
  pendulum3. **Cause unknown.** Candidates: the reflector tilting or wobbling after the
  release, echoes from other parts of it, or the hand moving away. The turning seen in
  the video (about 10 to 15° during the swings of pendulum3 and 4) does not explain it
  by itself.
- The echo was weaker than expected: about 9 to 13 dB below a hand at 50 cm.
- Consecutive readings overlap by 87.5%, so 159 readings are roughly 20 independent ones.
- **No check against the pendulum formula:** the measured period (2.0 s) is longer than
  the string length gives (about 1.8 s for 79 cm). Air dragged along by the light, large
  reflector is a likely reason, not a proven one.

### Error budget (for speeds up to about 1 m/s)

| Source | Size (m/s) | From |
|---|---:|---|
| Video scale (2%) | up to 0.02 | scale video and vent comparison |
| Video clicks and smoothing | 0.02, up to 0.04 next to gaps | simulated pendulum |
| Radar frame blending (0.256 s) | about 0.03 at the peaks | simulation, Script 6 (3% low) |
| Radar interpolation | 0.003, up to 0.02 near the minimum speed | Scripts 5 and 6 |
| Radar jitter, strong tone | 0.0001 | Script 5 |
| Direction of motion (height, angle) | about 1%, 0.01 | geometry |
| **Known sources together** (root sum of squares) | **about 0.05** | |
| **Measured, first full swing** | **0.21** | not explained by the above |
| **Measured, after it** | **0.06** | about what the known sources give |

### Conclusions
1. The radar follows the motion with the right sign and shape, with almost no bias.
2. It does **not** meet the RMSE target: 0.151 m/s against 0.1 m/s.
3. After the first swing the error is about the size of the known sources. In the first
   swing something else adds most of the error.

### Limitations
- One target, one distance (1.1 m), straight at the antennas, up to about 1.2 m/s.
  Not tested from the README matrix: 3 m and 5 m, 30° and 60°, about 2 m/s, and people.
- 0.3 m/s, also in the matrix, is below the radar's minimum of about 0.4 m/s.

### If repeated
- Two floss lines 30 cm apart at the top, so the reflector cannot turn; more weight.
- A mark on the back corner itself, and the phone placed so it never leaves the picture.
- Film a scale object in the same video, at the corner's height.
- Decide beforehand to skip the release and start comparing after the first full swing.

**My own notes:** **[fill in]**
