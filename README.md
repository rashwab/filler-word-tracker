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
[Credits](#credits)

</div>

---

<table>
<tr>
<td>

**Filler Word Tracker** listens to your mic. When someone says **"bro"**, **"like"**, **"uhm"**, **"uh"** or **"dude"**, the whole screen flashes **red** with the word in the middle.

Every word gets its own **tally** for the day, and the counts go back to zero at **midnight**.

Your audio is processed **on your PC**. It is never saved or uploaded.

<p align="center">
<img src="docs/flash.png" alt="Red screen with the word bro in quotes" width="640"><br>
<em>What you see when you slip up</em>
</p>

</td>
</tr>
</table>

> [!WARNING]
> This app flashes the screen red. Fast repeats change the word instead of flashing again, but don't use it if flashing lights affect you.

## Installation

### Download the app

1. Open the [latest Windows builds](https://github.com/rashwab/filler-word-tracker/actions/workflows/build.yml) and click the top one with a green tick. You need to be signed in to GitHub.
2. Under **Artifacts**, download `FillerWordTracker-windows`.
3. Unzip it and run `FillerWordTracker.exe`.
4. Press **Start listening**.

### Or run it with Python

1. Install 64-bit [Python](https://www.python.org/downloads/) 3.11 to 3.13.
2. Download this repo and double-click `run.bat`.
3. Press **Start listening**.

> [!NOTE]
> The first start downloads a 55 MB speech model. After that, it works offline.

## Features

<img align="right" src="docs/window.png" alt="Main window with a tally for each word" width="300">

| | |
|:-:|---|
| 🟥 | Full-screen flash on every monitor |
| 💬 | The word you said, in quotes, dead centre |
| 🔢 | Daily total, plus tally marks for each word |
| 🕛 | Resets itself every day |
| ➕ | Add your own words and phrases |
| 📝 | Shows the last thing it heard |
| 🖱️ | Clicks go straight through the flash |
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
| Microphone | Windows default | Picks which mic to listen to |
| Sensitivity | Normal | High catches more "um" and "uh", with more false alarms |
| Reset counts at | 00:00 | Use 12:00 for noon |
| Flash strength | 75% | How solid the red is |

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
| [Kroko-ASR](https://huggingface.co/Banafo/Kroko-ASR) by Banafo | Speech model (CC-BY-SA), downloaded on first start |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | Runs the speech model |
| [Barlow](https://github.com/jpt/barlow) | Font (SIL Open Font License) |
| [ArminC AutoExec](https://github.com/ArmynC/ArminC-AutoExec) | README layout inspiration |
