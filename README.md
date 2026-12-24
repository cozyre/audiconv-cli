# audioconv

A command-line tool that converts audio files between formats using FFmpeg.

Supported output formats: `mp3`, `wav`, `flac`, `ogg`, `m4a`, `opus`.

## Requirements

- Python 3.9 or newer
- FFmpeg available on your PATH
- pipx (or uv) to install the tool globally

## Installation

### 1. Install the requirements

**Windows** (PowerShell)

```powershell
winget install Python.Python.3.13
winget install Gyan.FFmpeg
```

Open a new terminal, then:

```powershell
py -m pip install --user pipx
py -m pipx ensurepath
```

**macOS** (Homebrew)

```bash
brew install python ffmpeg pipx
pipx ensurepath
```

**Debian / Ubuntu**

```bash
sudo apt update
sudo apt install python3 ffmpeg pipx
pipx ensurepath
```

**Fedora**

```bash
sudo dnf install python3 ffmpeg-free pipx
pipx ensurepath
```

**Arch Linux**

```bash
sudo pacman -S python ffmpeg python-pipx
pipx ensurepath
```

### 2. Install audioconv

Open a new terminal in the project folder (the one containing `pyproject.toml`):

```bash
pipx install .
```

With uv, use `uv tool install .` instead.

### 3. Verify

```bash
ffmpeg -version
audioconv --help
```

## Usage

### Interactive mode

Just run `audioconv` with no arguments (or `-i` / `--interactive`) to launch a
guided menu in your terminal:

```bash
audioconv
```

You can choose to:
- Convert one or more specific files
- Convert an entire folder (with optional subfolder scanning)
- Pick which source file types (e.g. `.wav`, `.flac`) to convert
- Choose the output format and destination folder
- Decide whether to overwrite existing files

### Command-line mode

```
audioconv [PATH ...] [-t FORMAT] [-o DIR] [-r] [-f] [-i]
```

| Option              | Description                                                      |
|---------------------|------------------------------------------------------------------|
| `-t`, `--to FORMAT` | Output format (`mp3`, `wav`, `flac`, `ogg`, `m4a`, `opus`)       |
| `-o`, `--output DIR`| Save converted files to `DIR` instead of next to the originals   |
| `-r`, `--recursive` | Include subfolders when converting a folder                      |
| `-f`, `--force`     | Overwrite existing output files without asking                   |
| `-i`, `--interactive`| Launch interactive prompts                                      |
| `-h`, `--help`      | Show help and examples                                           |

By default, each converted file is saved next to the source file with the new
extension. When converting a folder with `-o`, subfolder structure is preserved
inside the output directory.

```bash
audioconv song.wav -t mp3
audioconv intro.mp3 outro.flac -t ogg
audioconv ./music -t mp3
audioconv ./music -t mp3 -r -o ./converted
audioconv "my recording.m4a" -t wav -f
```

When you pass a folder in an interactive terminal, `audioconv` scans the audio
files inside and lets you choose which extensions to convert. In non-interactive
scripts, it converts all supported input formats (`.mp3`, `.wav`, `.flac`,
`.ogg`, `.m4a`, `.opus`, `.aac`, `.wma`, `.aiff`, `.aif`, `.alac`, `.m4b`,
`.webm`).

## Audio quality

- `wav` and `flac` are lossless. `mp3`, `ogg`, `opus` and usually `m4a` are lossy.
- Converting lossy to lossless does not restore quality.
- Converting lossy to lossy loses more quality. Convert from lossless originals when possible.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `audioconv` is not recognized | Run `pipx ensurepath` and open a new terminal |
| `ffmpeg is not installed or not on PATH` | Install FFmpeg, then open a new terminal |
| `skipped (exists, use -f to overwrite)` | Add `-f`, or run interactively to choose per file |
| `skipped (already mp3)` | The source already has the target extension |

## Updating

### Apply code changes

After editing or pulling new code, run this in the project folder:

```bash
pipx install . --force
```

With uv: `uv tool install . --reinstall`

### Release a new version

1. Make and test your changes.
2. Update `version` in `pyproject.toml`.
3. Add an entry to the changelog below.
4. Reinstall using the command above.

### Add a format

Add its extension to `FORMATS` in `audioconv.py`. If FFmpeg's default quality
is not suitable, add options in `convert()`, as done for `mp3`.

### Update FFmpeg

| OS            | Command                                      |
|---------------|----------------------------------------------|
| Windows       | `winget upgrade Gyan.FFmpeg`                 |
| macOS         | `brew upgrade ffmpeg`                        |
| Debian/Ubuntu | `sudo apt update && sudo apt upgrade ffmpeg` |
| Fedora        | `sudo dnf upgrade ffmpeg-free`               |
| Arch          | `sudo pacman -Syu`                           |

## Uninstall

```bash
pipx uninstall audioconv
```

With uv: `uv tool uninstall audioconv`

## Changelog

### 0.2.0

- Added guided interactive mode when running `audioconv` with no arguments (or `-i`/`--interactive`) using `questionary` arrow-key menus.
- Added folder conversion with `-r`/`--recursive` subfolder support and source extension selection.
- Added `-o`/`--output` to save converted files to a custom directory (preserving subfolder structure for folders).
- Improved `--help` output with examples and added end-of-run conversion summary (converted, skipped, failed).
- Added interactive overwrite confirmation (Yes / No / Yes to all / No to all).

### 0.1.0

- Initial release.