"""Regenerates the supplementary figures in figures/ from the committed audio.

The notebook produces figures 01-05 inline. These two are zoomed / alternate
views of the same pipeline, rendered here so the README can show the parts of
the result that are hard to read at full 24-second scale.

    python tools/make_figures.py
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from scipy.io import wavfile

# --- the notebook pipeline, verbatim ------------------------------------
fs, audio = wavfile.read("pre_autotune.wav")
audio = audio / (2 ** 15)
if audio.ndim > 1:
    audio = np.mean(audio, axis=1)

low_cutoff, high_cutoff = 10, 1500

def box_filter(signal, cutoff_freq):
    length = int(fs / cutoff_freq)
    impulse = np.ones(length) / length
    return np.convolve(signal, impulse, mode="same")

lowpass = box_filter(audio, high_cutoff)
bandpass = lowpass - box_filter(lowpass, low_cutoff)

window_size = fs // 10
jump_size = window_size // 8
fft_freqs = np.fft.rfftfreq(window_size, d=1 / fs)
num_windows = (len(bandpass) - window_size) // jump_size + 1

pitches = np.full(num_windows, np.nan)
times = np.zeros(num_windows)
for i in range(num_windows):
    start = i * jump_size
    fft = np.abs(np.fft.rfft(bandpass[start:start + window_size]))
    peak = fft_freqs[np.argmax(fft)]
    if low_cutoff <= peak <= high_cutoff:
        pitches[i] = peak
    times[i] = (start + window_size // 2) / fs

scale = np.array([440 * 2 ** ((48 + o * 12 + s - 69) / 12)
                  for o in range(4) for s in range(12)])
targets = np.array([np.nan if np.isnan(p) else scale[np.argmin(np.abs(scale - p))]
                    for p in pitches])

# --- figure 06: the quantization staircase, zoomed ----------------------
T0, T1 = 8.0, 12.0
m = (times >= T0) & (times <= T1)
fig, ax = plt.subplots(figsize=(11, 5))
for f in scale[(scale > 120) & (scale < 560)]:
    ax.axhline(f, color="0.88", lw=0.8, zorder=0)
ax.plot(times[m], pitches[m], lw=1.6, color="#3b7dd8", label="Detected pitch", zorder=2)
ax.step(times[m], targets[m], where="mid", lw=2.0, color="#e8710a",
        label="Corrected to nearest note", zorder=3)
ax.set(xlabel="Time (s)", ylabel="Frequency (Hz)", xlim=(T0, T1), ylim=(120, 560),
       title="Pitch correction: continuous vocal pitch snapped to the note grid")
ax.legend(loc="upper right", framealpha=0.95)
fig.tight_layout()
fig.savefig("figures/06_pitch_staircase_zoom.png", dpi=160)
print("wrote figures/06_pitch_staircase_zoom.png")

# --- figure 07: spectrograms, before vs after ---------------------------
_, corrected = wavfile.read("audio/autotuned_output.wav")
corrected = corrected / (2 ** 15)
if corrected.ndim > 1:
    corrected = np.mean(corrected, axis=1)

fig, axes = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True, sharey=True)
for ax, sig, title in ((axes[0], bandpass, "Before: harmonics glide continuously between notes"),
                       (axes[1], corrected, "After: harmonics hold flat on the corrected pitch")):
    ax.specgram(sig, NFFT=4096, Fs=fs, noverlap=3840, cmap="magma", vmin=-150, vmax=-45)
    ax.set(xlim=(T0, T1), ylim=(0, 1300), ylabel="Frequency (Hz)", title=title)
axes[1].set_xlabel("Time (s)")
fig.tight_layout()
fig.savefig("figures/07_spectrogram_before_after.png", dpi=160)
print("wrote figures/07_spectrogram_before_after.png")
