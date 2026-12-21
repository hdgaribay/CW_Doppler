"""Radar settings and safety limits, shared by every module and script.

Frequencies in Hz, gains in dB, ADC levels in counts. Change a value here,
not in the code that uses it.
"""
fc = 2.475e9
fs = 1e6
f_tone = 100e3
decim = 500
N_fft = 512
hop = 64
guard_hz = 4
uri = "ip:192.168.2.1"
rx_gain_db = 10
tx_atten_db = -40
tx_atten_max_db = -20
rx_buffer_size = 2**16
ism_lo = 2.400e9
ism_hi = 2.4835e9
adc_clip_counts = 2040     
adc_full_scale = 2048       # 12-bit ADC full scale is about ±2048; warn at or above this