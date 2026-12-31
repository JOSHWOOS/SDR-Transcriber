# SDR-Transcriber

**Local speech-to-text transcription for software-defined radio (SDR) recordings.**

SDR-Transcriber automatically monitors a designated folder for new SDR recordings (WAV or MP3), transcribes radio communications locally using [faster-whisper](https://github.com/SYSTRAN/faster-whisper), and generates organized daily text logs by date and radio channel.

All audio processing and transcription take place on your local PC. No cloud-based transcription service is required.

## Quick Start

**Requirements:** Windows 10/11 (64-bit)

1. Download the project using **Code → Download ZIP** and extract the contents.
2. Double-click `run.bat` to launch the application. Python and required dependencies will be installed automatically if needed.
3. Select your recording and log directories.
4. Click **Start** to begin monitoring and transcription.

**First-time setup:** An internet connection is required to install dependencies and download the speech recognition model. The model downloads automatically the first time you click **Start**.

## Transcription & Log Management

By default, transcription logs are saved in the `RadioLogs` directory within your Windows user folder. You can specify a different destination through the application.

Transcriptions are organized into daily text logs by date and radio channel, making recorded communications easier to review and search.

### File Identification

- **Standard naming convention:** Files following the format `YYYYMMDD_HHMMSS_Channel.wav` are automatically categorized using the date and channel information in the filename.
- **Unrecognized filenames:** Files that do not follow the standard naming convention are categorized under `unknown`, using their file modification date.
- **Baseband recordings:** Files containing `baseband` in the filename are automatically skipped.

**Important:** Only recordings created after you click **Start** are processed. Existing recordings are not automatically transcribed.

## Troubleshooting

| Issue | Recommended solution |
|---|---|
| DLL load failed | Install the [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist). |
| Setup or dependencies are corrupted | Delete the `.venv` directory and run `run.bat` again. |

## Important Notice

Transcripts are generated using automated speech recognition and may contain errors, omissions, or inaccurate interpretations. They should not be considered verified or authoritative records of radio communications.

Radio monitoring, recording, and redistribution laws vary by jurisdiction. Users are responsible for ensuring their use of this software complies with all applicable laws and regulations.

## License

Copyright © 2026 Joshwoos.

Released under the **GNU General Public License v3.0 or later (GPL-3.0-or-later)**.

See the [LICENSE](LICENSE) file for full licensing terms.

## Credits

Developed by **Joshwoos**, with assistance from **Claude**, an AI assistant developed by Anthropic.
