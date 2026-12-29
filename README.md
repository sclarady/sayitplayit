# Say It Play It

Talking games for children who are learning to speak. Any sound the child makes on their turn makes something happen: a car flies off a ramp, a rocket launches, a train pulls away. Nothing is ever marked wrong.

It runs on **Windows** and **Linux**, works offline, and stays on one screen until a grown-up types a PIN.

## The games

| Game | Practises | What a try does |
|---|---|---|
| Letter Bath | Letters A–Z | Splashes foam letters into the tub |
| Count Rocket | Numbers 1–10 | Fuels and launches a rocket |
| Paint Splash | Colors | Throws paint on a picture |
| Balloon Up | VC words: up, on, eat | Lifts a hot air balloon |
| Go Car | CV words: no, go, two | Sends a car off a ramp |
| Word Machine | CVC words: cat, cup, bus | Build the word from letters, then a try turns the gears |
| Choo-Choo Train | CVCV words: mama, bye-bye | Drives a train, one car per beat |

A friendly talking face beside the word card moves its mouth with the voice, showing how each sound is made: lips together for m, b and p, top teeth on the lip for f, round lips for oo, a wide smile for ee. It follows your own recordings too, and can be hidden under **Play** in the grown-ups' area.

Each word is shown, then said. Then it is the child's turn. If they stay quiet, the word is said again slowly, and then the game goes on by itself, so silence never means losing.

## Download

Get the newest version from the **[Releases page](https://github.com/sclarady/sayitplayit/releases)**:

- Windows: `SayItPlayIt-…-Setup.exe`
- Linux (Ubuntu, Kubuntu, Mint, Debian): `sayitplayit_…_all.deb`

### Installing on Windows

1. Double-click the Setup file.
2. Windows may say **"Windows protected your PC."** This happens with new programs from small developers. Click **More info**, then **Run anyway**.
3. The first time the game listens, Windows may ask to use the microphone. Allow it. If the game never hears anything, open **Settings → Privacy & security → Microphone** and turn on **Let desktop apps access your microphone**.

### Installing on Linux

Double-click the `.deb` file to open it in your software installer, then click **Install**.

Or, in a terminal, in the folder with the file: `sudo apt install ./sayitplayit_*_all.deb`

### New versions

When there is a newer version, the grown-ups' area says so and has a button. On Linux, **Close and update** closes the game, downloads the new version, checks it, asks for your password and installs it. On Windows, **Close and download** closes the game and opens the download page; install the new version over the old one. Nothing is installed until you click, and the child never sees the notice. Your PIN, words, recordings and progress stay.

## Before the child plays

1. **Choose a PIN.** You'll be asked the first time it starts.
2. **Screens:** pick which monitor to play on. Other monitors go black.
3. **Sound:** click **Check my room** so it learns to ignore your usual background noise.
4. **Words:** pick the words to practise. You can record your own voice for any word, add new words, and add photos of the child's own things.

## Using your own voice

Anything the game says can be replaced with your own voice. In the grown-ups' area, open **Words**:

- **Record** a word with the microphone, or click **File…** to use a sound file.
- **Game phrases** has the four things it says as praise: Yes!, I heard you!, You did it!, and Wow!
- **Use a folder of sounds…** brings in many at once. Name each file after the word, like `cat.wav`, `bye-bye.wav`, `I heard you.wav`, `A.wav` for a letter or `one.wav` for a number. Capitals and spaces don't matter. `two.wav` is used for both the number 2 and the word "two".
- **Save list of everything it says…** saves a spreadsheet with all 111 clips and their file names, to use as a checklist.

Files must be **WAV**. Phones and the Windows Sound Recorder usually save .m4a or .mp3: open those in the free program [Audacity](https://www.audacityteam.org/) and use **File → Export Audio → WAV**. The game trims silence at the start and end and evens out the loudness, so the recordings don't need to be perfect. **Use computer voice** puts the original back.

## Keys for grown-ups

| Key | What it does |
|---|---|
| **Esc** (or the small lock, top right) | Opens the grown-ups' area after the PIN |
| **F8** | Mute or unmute the game's sound |
| **F9** or **Page Down** | Count a try the microphone missed |

## How locked in is it?

While playing, it stays on one screen and keeps focus, and it blocks the usual ways out: Alt+F4, Alt+Tab, the Windows key and Ctrl+Esc.

No program can block **Ctrl+Alt+Del** or **Windows+L** on Windows, or **Ctrl+Alt+F1–F6** on Linux. If that matters, the simplest answer is a grown-up nearby, or a separate computer account for the child.

Windows **Pro**, **Enterprise** and **Education** also have their own kiosk mode (Settings → Accounts → Other users → **Set up a kiosk**), which can lock a child's account to one program. Windows Home doesn't include it.

## Forgot the PIN?

- **Windows:** close the game, open the folder `%APPDATA%\Say It Play It` (paste that into the File Explorer address bar), and delete `settings.json`. Recordings and progress are kept, but other settings go back to how they started.
- **Linux:** run `sayitplayit --reset-pin` in a terminal.

## Privacy

The game only goes online to ask GitHub for the newest version number. It does this at most once a day, only while the grown-ups' area is open, never while a child is playing. Nothing about you or the child is sent. You can turn it off in the grown-ups' area, under **Screens**. The microphone is used only to notice that a sound was made; words are never recognised or scored. Recordings of the child are never saved. Recordings you make of your own voice stay on your computer.

## Building it yourself

Requires Python 3.8+ and PyQt5 (on Windows, also certifi: `pip install PyQt5==5.15.11 certifi`).

- Run from the source: `python3 app/main.py`
- Linux installer: `sh packaging/linux/build-deb.sh`
- Windows installer: `pyinstaller packaging/windows/sayitplayit.spec`, then compile `packaging/windows/installer.iss` with Inno Setup.

Pushing a tag such as `v1.2.0` makes GitHub build both installers and attach them to a new release.

## Support

If this app helped you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/sclarady).

## Credits and license

Made by Shawn M. Clarady. Questions or ideas: **tuxsync@outlook.com**

Say It Play It is free software under the **GNU General Public License version 3** (see `LICENSE`). Pictures are Microsoft Fluent Emoji (MIT), the voice is a blend of "Heart" and "Sarah" from [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Apache License 2.0), and the typeface is Andika by SIL International (SIL Open Font License). Full details are in `CREDITS.txt`.
