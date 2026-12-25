# Filler Word Tracker

A Windows app that listens to your mic. When someone says "bro", "like", "uhm", "uh" or "dude", the whole screen flashes red with the word in the middle, and the day's count goes up. Counts reset every day at midnight.

![The flash](docs/flash.png)

<img src="docs/window.png" width="330" alt="Main window with a tally for each word">

## Run it

1. Install 64-bit [Python](https://www.python.org/downloads/) 3.11 to 3.13.
2. Download this repo and double-click `run.bat`.
3. Press **Start listening**. The first time, it downloads a 55 MB speech model.

To get an `.exe` instead, open the repo's **Actions** tab, pick the latest Windows build, and download `FillerWordTracker-windows`. Unzip it and run `FillerWordTracker.exe`.

## What you can change

- **Words:** add or remove any word or phrase in the main window. "Uhm" also covers um, umm and erm. "Uh" also covers er.
- **Reset time:** midnight by default. Set 12:00 in Settings for noon.
- **Microphone, sensitivity and flash strength** are in Settings too.

## Good to know

- Audio is processed on your PC. It is never saved or uploaded.
- It takes about half a second to a second and a half to react.
- In tests with synthetic voices, it caught 39 of 40 uses of "bro", "dude" and "like". It caught 29 of 36 drawn-out "um"s and "uh"s, but only 11 of 30 quick ones.
- It counts every "like", including "I like pizza".
- It hears whatever your mic hears, so friends on a headset call aren't counted.
- The flash can't appear over games in exclusive fullscreen. Use borderless windowed mode.
- **Photosensitivity:** this app flashes the screen red. Fast repeats change the word instead of flashing again, but don't use it if flashing lights affect you.

## How it works

The [Kroko](https://huggingface.co/Banafo/Kroko-ASR) streaming speech model runs through [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx). Whisper was avoided because it tends to leave out "um" and "uh". Four copies of the audio stream run slightly out of step, which reacts faster and catches more hesitations, and overlapping hits are counted once.

Run the tests with `pip install pytest` and `python -m pytest`. Set `RUN_SPEECH_TEST=1` to include the real speech test.

## Credits

- Speech model: Kroko-ASR community model by Banafo, CC-BY-SA. Downloaded on first use, not included here.
- Fonts: Barlow and Barlow Condensed, SIL Open Font License (`filler_tracker/fonts/OFL.txt`).
