<div align="center">

<img src="docs/banner.svg" alt="Filler Word Tracker" width="720">

---

**A Windows app that calls you out every time you say "bro".**

[![Windows build](https://github.com/rashwab/filler-word-tracker/actions/workflows/build.yml/badge.svg)](https://github.com/rashwab/filler-word-tracker/actions/workflows/build.yml)
[![Last commit](https://img.shields.io/github/last-commit/rashwab/filler-word-tracker?style=flat-square&logo=github)](https://github.com/rashwab/filler-word-tracker/commits/main)
[![Open issues](https://img.shields.io/github/issues/rashwab/filler-word-tracker?style=flat-square&logo=github)](https://github.com/rashwab/filler-word-tracker/issues)

[Installation](#installation) •
[Features](#features) •
[Words](#words) •
[Settings](#settings) •
[Accuracy](#accuracy) •
[How it works](#how-it-works) •
[Credits](#credits) •
[License](#license)

</div>

---

<table>
<tr>
<td>

**Filler Word Tracker** listens to your mic. When someone says **"bro"**, **"like"**, **"uhm"**, **"uh"** or **"dude"**, the whole screen flashes **red** with the word in the middle and a **sound effect** plays.

Every word gets its own **tally** for the day, and the counts go back to zero at **midnight**.

Your audio is processed **on your PC**. It is never saved or uploaded.

<p align="center">
<img src="docs/demo.gif" alt="Demo: each filler word turns the screen red and adds one to the count" width="760"><br>
<em>The app reacting to a recorded clip (this GIF flashes red)</em>
</p>

</td>
</tr>
</table>

> [!WARNING]
> This app flashes the screen red. Fast repeats change the word instead of flashing again, but don't use it if flashing lights affect you.

## Installation

You need a Windows PC with a microphone. Pick **one** of the two ways below.

### Way 1: Download the app (easiest)

Everything is included, so it works offline from the first start.

**Step 1. Sign in to GitHub.** The download only shows when you're signed in.

**Step 2. Open the [builds page](https://github.com/rashwab/filler-word-tracker/actions/workflows/build.yml?query=branch%3Amain+is%3Asuccess)** and click the **top** build in the list.

**Step 3. Scroll down to "Artifacts"** and click **FillerWordTracker-windows**. A zip file downloads.

**Step 4. Unzip it.** Open your Downloads folder, right-click the zip, choose **Extract All**, then click **Extract**.

**Step 5. Open the new folder and double-click `Start Filler Word Tracker`.** Keep everything in that folder together.

> [!NOTE]
> The app runs on the official Python program, signed by the Python Software Foundation, and every build is scanned with Microsoft Defender before it's uploaded. Your browser or Windows may still ask if you trust it, because it's new. If a warning names a specific threat, don't run it, and [open an issue](https://github.com/rashwab/filler-word-tracker/issues).

Now go to [First start](#first-start).

### Way 2: Run it with Python

**Step 1. Install Python.** Get 64-bit Python 3.11 to 3.14 from [python.org](https://www.python.org/downloads/windows/).

**Step 2. Download the code.** At the top of this page, click the green **Code** button, then **Download ZIP**.

**Step 3. Unzip it.** Right-click the zip, choose **Extract All**, then click **Extract**.

**Step 4. Open the folder and double-click `run.bat`.** The first time, a black window installs everything. Leave it alone for a few minutes. The app opens when it's done.

Next time, just double-click `run.bat` again.

### First start

**Step 1. Plug in your mic** and click **Start listening**.

**Step 2. Wait a few seconds.** When the top left says **Listening**, it's ready. If you used Way 2, it downloads a 55 MB speech model the first time.

**Step 3. Talk.** The small bar next to "Listening" moves when the mic hears you.

**Step 4. Say "bro".** The screen flashes red and the count goes up by one.

### If it doesn't hear you

| Problem | Fix |
|---|---|
| The bar doesn't move | Click **Settings** and pick your mic by name instead of "System default" |
| The bar still doesn't move | In Windows, open **Settings → Privacy & security → Microphone**. Turn on **Microphone access** and **Let desktop apps access your microphone** |
| The bar moves but words get missed | Speak closer to the mic, or set **Sensitivity** to High |
| It counts, but you see no flash | Your game is in exclusive fullscreen. Switch it to borderless windowed |
| The speech model won't download (Way 2) | Check your internet, then click **Start listening** again. Or use Way 1, which has it built in |

## Features

<img align="right" src="docs/window.png" alt="Main window with a tally for each word" width="300">

| | |
|:-:|---|
| 🟥 | Full-screen flash on every monitor |
| 💬 | The word you said, in quotes, dead centre |
| 🔊 | A chime that climbs higher the more you slip up in a row |
| 🔢 | Daily total, plus tally marks for each word |
| 🕛 | Resets itself every day |
| ➕ | Add your own words and phrases |
| 📝 | Shows the last thing it heard |
| 🖱️ | Never takes you out of what you're doing: clicks go straight through |
| 🔒 | No account, no cloud |

<br clear="right">

## Words

| Word | Also counts |
|---|---|
| bro | |
| like | |
| dude | |
| uhm | um, umm, erm |
| uh | uhh, er |

Add or remove any word in the main window. Phrases like "you know" work too.

## Settings

| Setting | Default | What it does |
|---|---|---|
| Microphone | System default | Picks which mic to listen to |
| Sensitivity | Normal | High catches more "um" and "uh", with more false alarms |
| Reset counts at | 00:00 | Use 12:00 for noon |
| Flash strength | 75% | How solid the red is |
| Sound | Combo chime | Or pick Pop, Bass boom or Off |
| Volume | 60% | How loud the sound is |

## Accuracy

Tested with computer-generated voices:

| Said | Caught |
|---|---|
| "bro", "dude", "like" | 39 of 40 |
| Drawn-out "um" and "uh" | 29 of 36 |
| Quick "um" and "uh" | 11 of 30 |

- The flash usually comes half a second to a second and a half after the word.
- Every "like" counts, even "I like pizza".
- It only hears your mic, so friends on a headset call aren't counted.
- Games in exclusive fullscreen hide the flash. Use borderless windowed.

## How it works

```
mic → 4 overlapping audio streams → speech model → word match → flash + tally
```

Many speech models leave out "um" and "uh", so this one is tuned to keep them. The four streams run slightly out of step, which makes it react faster and miss less. A word heard by more than one stream is counted once.

To run the tests, use `pip install pytest`, then `python -m pytest`.

## Credits

| | |
|---|---|
| [Kroko-ASR](https://huggingface.co/Banafo/Kroko-ASR) by Banafo | Speech model (CC-BY-SA), included unmodified in the app download |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | Runs the speech model |
| [Barlow](https://github.com/jpt/barlow) | Font (SIL Open Font License) |
| [ArminC AutoExec](https://github.com/ArmynC/ArminC-AutoExec) | README layout inspiration |

## License

The code is under the [MIT License](LICENSE). The speech model and fonts keep their own licenses, listed in [Credits](#credits).
