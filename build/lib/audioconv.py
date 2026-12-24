"""Convert audio files between formats using FFmpeg."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

FORMATS = ("mp3", "wav", "flac", "ogg", "m4a", "opus")


def convert(source: Path, target_format: str, overwrite: bool = False) -> Path:
    """Convert one file and return the output path."""
    target = source.with_suffix(f".{target_format}")
    if not source.is_file():
        raise ValueError(f"file not found: {source}")
    if target.resolve() == source.resolve():
        raise ValueError(f"already {target_format}: {source}")
    if target.exists() and not overwrite:
        raise ValueError(f"output exists (use -f): {target}")

    command = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(source), "-vn"]
    if target_format == "mp3":
        command += ["-q:a", "2"]  # VBR, about 190 kbps
    command.append(str(target))

    subprocess.run(command, check=True)
    return target


def main() -> int:
    """Parse arguments and convert each input file."""
    parser = argparse.ArgumentParser(description="Convert audio files.")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("-t", "--to", required=True, choices=FORMATS)
    parser.add_argument("-f", "--force", action="store_true", help="overwrite")
    args = parser.parse_args()

    if shutil.which("ffmpeg") is None:
        parser.error("ffmpeg is not installed or not on PATH")

    failed = 0
    for source in args.files:
        try:
            print(convert(source, args.to, args.force))
        except (ValueError, subprocess.CalledProcessError) as error:
            print(f"error: {error}", file=sys.stderr)
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())