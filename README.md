# SDR-Transcriber

**Local speech-to-text transcription for software-defined radio (SDR) recordings.**

SDR-Transcriber monitors a designated folder for new SDR recordings (WAV or MP3), transcribes them locally using [faster-whisper](https://github.com/SYSTRAN/faster-whisper), and generates organized daily text logs by date and radio channel.

All audio processing and transcription take place on your own PC. No cloud-based transcription service is required. 

## Application Preview

![SDR-Transcriber Main Window](screenshotsmain-window.png)

## Quick Start — Windows

**Requirements:** Windows 10/11 (64-bit)

1. Download this project using **Code → Download ZIP** and extract it.
2. Double-click `run.bat`. It installs Python and required dependencies if needed, then launches the application.
3. Select your recording and log directories.
4. Click **Start** to begin monitoring and transcription.

**First-time setup:** An internet connection is required. The speech recognition model downloads automatically the first time you click **Start**.

## Quick Start — Linux

1. Download and extract this project.
2. Open a terminal in the project directory.
3. Run the following command:

   ```bash
   bash run.sh
   ```

If Python, Tkinter, or virtual environment (`venv`) support is missing, the setup script will ask for permission before attempting to install the required packages using `sudo`.

Supported package managers:
- `apt` (Debian/Ubuntu)
- `dnf` (Fedora)
- `pacman` (Arch Linux)

## Transcription & Log Management

By default, transcription logs are saved in the `RadioLogs` directory within your user folder. You can choose a different destination through the application.

Transcriptions are organized into daily text logs by date and radio channel.

### File Identification

- **Standard filenames:** Files named in the format `YYYYMMDD_HHMMSS_Channel.wav` are categorized using the date and channel information in the filename.
- **Unrecognized filenames:** Files that do not follow the standard naming convention are categorized under `unknown`, using their file modification date.
- **Baseband recordings:** Files containing `baseband` in the filename are automatically skipped.

**Important:** Only recordings made after you click **Start** are processed. Existing recordings are not automatically transcribed.

## Troubleshooting

| Issue | Recommended solution |
|---|---|
| DLL load failed (Windows) | Install the [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist). |
| Setup or dependencies are corrupted | Delete the `.venv` directory and rerun `run.bat` on Windows or `bash run.sh` on Linux. |
| Linux dependency installation fails | Verify that your distribution uses `apt`, `dnf`, or `pacman` and that your account has `sudo` privileges. |

## Important Notice

Transcripts are generated using automated speech recognition and may contain errors or omissions. They should not be considered verified or authoritative records of radio communications.

Radio monitoring, recording, and redistribution laws vary by jurisdiction. Users are responsible for ensuring their use of this software complies with applicable laws and regulations.

## License

Copyright (C) 2026 Josh Woosley. 

Released under the **GNU General Public License v3.0 or later (GPL-3.0-or-later)**.

See the [LICENSE](LICENSE) file for full licensing terms.

## Credits

Developed by **Josh Woosley**, with assistance from **Claude**, an AI assistant developed by Anthropic.
