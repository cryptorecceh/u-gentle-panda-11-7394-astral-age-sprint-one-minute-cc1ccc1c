"""Build the Astral Age Sprint video from its eight still frames (V2).

Pure Python standard library plus ffmpeg (called as a subprocess).

What it does:
  1. Synthesises an original 60-second synth-pad soundtrack in Python
     (chord progression Cmaj9 -> Am9 -> Fmaj9 -> Gadd9, each chord
     7.5 seconds, repeated twice, with a soft bell arpeggio on top)
     and writes it as 44.1 kHz 16-bit mono WAV (audio.wav).
  2. Assembles the eight vertical stills in assets/frames/ into a
     1080x1920, 24 fps, 60-second MP4 (video.mp4) with a slow Ken
     Burns zoom on each 7.5-second scene, hard cuts between scenes,
     H.264 video (crf 20, preset slow) and AAC audio (128k).

V2 changes vs V1 (the eight frames in assets/frames/ are new):
  1. opening — close-up hooded traveller, glowing sigil, "ASTRAL AGE"
  2. chrome sun + retro grid horizon, traveller silhouette
  3. portal rings — traveller raises the orb to towering chrome rings
  4. aurora citadel — crystal-spire city, green-teal aurora
  5. orb close-up — gloved hand, chrome orb, igniting sigils
  6. star sea — chrome skiff on a liquid starfield, twin moons
  7. climax — newborn star blooming into a blazing golden portal
  8. bookend — traveller on the chrome cliff, turned toward viewer

Deterministic and re-runnable: running `python3 build_video.py`
from the repo root regenerates video.mp4 (and audio.wav).
No network, no absolute paths, no secrets.
"""

import math
import os
import struct
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES_DIR = os.path.join(HERE, "assets", "frames")
AUDIO_PATH = os.path.join(HERE, "audio.wav")
VIDEO_PATH = os.path.join(HERE, "video.mp4")

SAMPLE_RATE = 44100
SCENE_SECONDS = 7.5
FPS = 24
WIDTH = 1080
HEIGHT = 1920

# V2 shot list (one scene per shot, in time order). Each scene's still
# is a frame of a shot that plays for the full 7.5 s, not a flash:
#   1. opening — close-up traveller, glowing sigil, "ASTRAL AGE"
#   2. chrome sun + retro grid horizon, traveller silhouette
#   3. portal rings — traveller raises the orb, gold light
#   4. aurora citadel — crystal-spire city, green-teal aurora
#   5. orb close-up — gloved hand, chrome orb, igniting sigils
#   6. star sea — chrome skiff, liquid starfield, twin moons
#   7. climax — newborn star blooming into a blazing golden portal
#   8. bookend — traveller on the chrome cliff, turned toward viewer
SCENE_NAMES = [
    "opening", "chrome-sun", "portal-rings", "aurora-citadel",
    "orb-closeup", "star-sea", "climax", "bookend",
]

# Chord progression, one chord per scene; the four chords repeat twice
# to fill the 60-second runtime. Frequencies in Hz.
CHORDS = [
    # Cmaj9: C3 E3 G3 B3 D4
    [130.81, 164.81, 196.00, 246.94, 293.66],
    # Am9: A2 C3 E3 G3 B3
    [110.00, 130.81, 164.81, 196.00, 246.94],
    # Fmaj9: F2 A2 C3 E3 G3
    [87.31, 110.00, 130.81, 164.81, 196.00],
    # Gadd9: G2 B2 D3 F#3 A3
    [98.00, 123.47, 146.83, 185.00, 220.00],
]
CHORDS = CHORDS + CHORDS  # eight scenes, 60 seconds total

# Bell arpeggio: one bell every 1.875 s, cycling chord tones up an octave.
BELL_EVERY = 1.875
BELL_DECAY = 1.4


def chord_envelope(t_in_chord):
    """Slow attack, gentle release inside one 7.5 s chord."""
    attack = min(1.0, t_in_chord / 2.0)
    remaining = SCENE_SECONDS - t_in_chord
    release = min(1.0, remaining / 1.5)
    return attack * release


def make_audio():
    total_seconds = SCENE_SECONDS * len(CHORDS)
    total_samples = int(total_seconds * SAMPLE_RATE)
    samples = [0.0] * total_samples

    for chord_index, freqs in enumerate(CHORDS):
        start = int(chord_index * SCENE_SECONDS * SAMPLE_RATE)
        count = int(SCENE_SECONDS * SAMPLE_RATE)
        # Two oscillators per note: a sine and one detuned +0.3%.
        phases = [0.0] * (2 * len(freqs))
        steps = []
        for freq in freqs:
            steps.append(2.0 * math.pi * freq / SAMPLE_RATE)
            steps.append(2.0 * math.pi * freq * 1.003 / SAMPLE_RATE)
        for n in range(count):
            t = n / SAMPLE_RATE
            env = chord_envelope(t)
            value = 0.0
            for k in range(len(phases)):
                phases[k] += steps[k]
                value += math.sin(phases[k])
            samples[start + n] += 0.055 * env * value

    # Bell arpeggio on top: chord tones, two octaves up, exponential decay.
    bell_time = 0.0
    bell_index = 0
    while bell_time < total_seconds:
        chord = CHORDS[int(bell_time // SCENE_SECONDS)]
        freq = chord[bell_index % len(chord)] * 4.0
        start = int(bell_time * SAMPLE_RATE)
        length = int(BELL_DECAY * 2.5 * SAMPLE_RATE)
        phase = 0.0
        step = 2.0 * math.pi * freq / SAMPLE_RATE
        for n in range(length):
            pos = start + n
            if pos >= total_samples:
                break
            decay = math.exp(-n / (SAMPLE_RATE * BELL_DECAY))
            phase += step
            samples[pos] += 0.16 * decay * math.sin(phase)
        bell_time += BELL_EVERY
        bell_index += 1

    # Gentle overall fade in (first 2 s) and fade out (last 3 s).
    fade_in = int(2.0 * SAMPLE_RATE)
    fade_out = int(3.0 * SAMPLE_RATE)
    for n in range(total_samples):
        if n < fade_in:
            samples[n] *= n / fade_in
        elif n >= total_samples - fade_out:
            samples[n] *= (total_samples - n) / fade_out

    # Clamp and pack as 16-bit mono PCM.
    pcm = bytearray()
    for value in samples:
        if value > 1.0:
            value = 1.0
        elif value < -1.0:
            value = -1.0
        pcm += struct.pack("<h", int(value * 32767))
    with wave.open(AUDIO_PATH, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(bytes(pcm))
    print("wrote %s (%.1f s)" % (AUDIO_PATH, total_seconds))


def scene_filter(index):
    """Ken Burns zoom for one scene: alternate zoom-in / zoom-out."""
    frames = int(SCENE_SECONDS * FPS)
    if index % 2 == 0:
        zoom = "min(1.05+0.0004*on,1.12)"
    else:
        zoom = "max(1.12-0.0004*on,1.05)"
    return (
        "[{i}:v]scale=1296:2304,"
        "zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        ":d={d}:s={w}x{h}:fps={fps},format=yuv420p[v{i}]".format(
            i=index, z=zoom, d=frames, w=WIDTH, h=HEIGHT, fps=FPS
        )
    )


def make_video():
    frame_files = []
    for index in range(1, 9):
        path = os.path.join(FRAMES_DIR, "frame-%02d.png" % index)
        if not os.path.isfile(path):
            sys.exit("missing frame: %s" % path)
        frame_files.append(path)

    cmd = ["ffmpeg", "-v", "error", "-y"]
    for path in frame_files:
        # A single still per input: zoompan then expands it to d frames.
        # (Looping the still would feed zoompan many input frames and
        # multiply the scene length.)
        cmd += ["-i", path]
    cmd += ["-i", AUDIO_PATH]

    filters = []
    for index in range(8):
        filters.append(scene_filter(index))
    filters.append("".join("[v%d]" % i for i in range(8)) +
                   "concat=n=8:v=1:a=0[vout]")
    cmd += [
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "8:a",
        "-c:v", "libx264", "-crf", "20", "-preset", "slow",
        "-r", str(FPS), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", "-shortest",
        "-t", str(SCENE_SECONDS * 8),
        VIDEO_PATH,
    ]
    subprocess.run(cmd, check=True)
    size = os.path.getsize(VIDEO_PATH)
    print("wrote %s (%d bytes, %.1f s, %dx%d, %d fps)"
          % (VIDEO_PATH, size, SCENE_SECONDS * 8, WIDTH, HEIGHT, FPS))


def main():
    make_audio()
    make_video()


if __name__ == "__main__":
    main()
