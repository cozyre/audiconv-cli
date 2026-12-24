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

```
audioconv FILE [FILE ...] -t FORMAT [-f]
```

| Option        | Description               |
|---------------|---------------------------|
| `-t`, `--to`  | Output format (required)  |
| `-f`, `--force` | Overwrite existing output |
| `-h`, `--help`  | Show help                 |

The output is saved next to the source file, with the new extension.

```bash
audioconv song.wav -t mp3
audioconv intro.mp3 outro.flac -t ogg
audioconv "my recording.m4a" -t wav -f
```

### Converting a whole folder

**macOS and Linux**

```bash
audioconv *.wav -t mp3
```

**Windows PowerShell** (wildcards are not expanded automatically)

```powershell
audioconv (Get-ChildItem *.wav).FullName -t mp3
```

**Windows Command Prompt**

```bat
for %f in (*.wav) do audioconv "%f" -t mp3
```

In a `.bat` file, write `%%f` instead of `%f`.

## Audio quality

- `wav` and `flac` are lossless. `mp3`, `ogg`, `opus` and usually `m4a` are lossy.
- Converting lossy to lossless does not restore quality.
- Converting lossy to lossy loses more quality. Convert from lossless originals when possible.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `audioconv` is not recognized | Run `pipx ensurepath` and open a new terminal |
| `ffmpeg is not installed or not on PATH` | Install FFmpeg, then open a new terminal |
| `output exists` | Add `-f`, or rename the existing file |
| `already mp3` (or another format) | The source already has the target extension |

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

### 0.1.0

- Initial release.