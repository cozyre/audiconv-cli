"""Convert audio files between formats using FFmpeg."""

import argparse
import os
import shlex
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Optional

try:
    import questionary
except ImportError:  # pragma: no cover - optional fallback when run directly
    questionary = None  # type: ignore[assignment]

FORMATS = ("mp3", "wav", "flac", "ogg", "m4a", "opus")
INPUT_EXTENSIONS = frozenset(
    f".{ext}"
    for ext in (*FORMATS, "aac", "wma", "aiff", "aif", "alac", "m4b", "webm")
)

USAGE_EXAMPLES = """\
Examples:
  audioconv                          Start interactive mode
  audioconv song.wav -t mp3          Convert a single file
  audioconv a.wav b.flac -t ogg      Convert multiple files
  audioconv ./music -t mp3           Convert all audio files in a folder
  audioconv ./music -t mp3 -r        Include subfolders
  audioconv ./music -t mp3 -o ./out  Save converted files to ./out
  audioconv song.wav -t mp3 -f       Overwrite existing output file

Supported output formats:
  mp3, wav, flac, ogg, m4a, opus
"""


def _check_cancelled(value):
    if value is None:
        raise KeyboardInterrupt
    return value


def prompt_select(message: str, choices: list[tuple[str, str]]) -> str:
    """Prompt the user to pick one option. Choices are (label, value) pairs."""
    if questionary is not None:
        q_choices = [
            questionary.Choice(title=label, value=value)
            for label, value in choices
        ]
        return _check_cancelled(
            questionary.select(message, choices=q_choices).ask()
        )

    print(f"\n{message}")
    for index, (label, _) in enumerate(choices, start=1):
        print(f"  {index}) {label}")
    while True:
        raw = input(f"Choose [1-{len(choices)}]: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(choices):
            return choices[int(raw) - 1][1]
        for label, value in choices:
            if raw.lower() in (label.lower(), value.lower()):
                return value
        print(f"Please enter a number between 1 and {len(choices)}.")


def prompt_checkbox(
    message: str, choices: list[tuple[str, str]], default_checked: bool = True
) -> list[str]:
    """Prompt the user to pick one or more options."""
    if questionary is not None:
        q_choices = [
            questionary.Choice(title=label, value=value, checked=default_checked)
            for label, value in choices
        ]
        return _check_cancelled(
            questionary.checkbox(message, choices=q_choices).ask()
        )

    print(f"\n{message}")
    for index, (label, _) in enumerate(choices, start=1):
        print(f"  {index}) {label}")
    default_hint = "all" if default_checked else "none"
    while True:
        raw = input(
            f"Enter numbers separated by commas, or 'all' (default: {default_hint}): "
        ).strip()
        if not raw:
            return [value for _, value in choices] if default_checked else []
        if raw.lower() == "all":
            return [value for _, value in choices]
        selected: list[str] = []
        valid = True
        for part in raw.split(","):
            token = part.strip()
            if token.isdigit() and 1 <= int(token) <= len(choices):
                value = choices[int(token) - 1][1]
                if value not in selected:
                    selected.append(value)
            else:
                valid = False
                break
        if valid:
            return selected
        print("Invalid selection. Use comma-separated numbers or 'all'.")


def prompt_confirm(message: str, default: bool = False) -> bool:
    """Prompt the user for a yes/no confirmation."""
    if questionary is not None:
        return _check_cancelled(
            questionary.confirm(message, default=default).ask()
        )

    suffix = "[Y/n]" if default else "[y/N]"
    while True:
        raw = input(f"{message} {suffix}: ").strip().lower()
        if not raw:
            return default
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False
        print("Please answer y or n.")


def prompt_path(message: str, only_directories: bool = False) -> str:
    """Prompt the user for a file or directory path."""
    if questionary is not None:
        return _check_cancelled(
            questionary.path(message, only_directories=only_directories).ask()
        ).strip()
    return input(f"{message}: ").strip()


def parse_user_paths(raw: str) -> list[Path]:
    """Parse one or more user-entered paths (supports quotes and drag-and-drop)."""
    raw = raw.strip()
    if not raw:
        return []
    try:
        tokens = shlex.split(raw, posix=(os.name != "nt"))
    except ValueError:
        tokens = [raw]
    cleaned: list[Path] = []
    for token in tokens:
        item = token.strip().strip('"').strip("'")
        if item:
            cleaned.append(Path(item).expanduser())
    return cleaned


def resolve_target(
    source: Path,
    target_format: str,
    output_dir: Optional[Path] = None,
    base_dir: Optional[Path] = None,
) -> Path:
    """Compute the destination path for a converted audio file."""
    if output_dir is None:
        return source.with_suffix(f".{target_format}")
    if base_dir is not None:
        rel = source.relative_to(base_dir)
        return output_dir / rel.with_suffix(f".{target_format}")
    return output_dir / source.with_suffix(f".{target_format}").name


def collect_audio_files(folder: Path, recursive: bool) -> list[Path]:
    """Return sorted audio files in folder matching INPUT_EXTENSIONS."""
    iterator = folder.rglob("*") if recursive else folder.iterdir()
    files = [
        path
        for path in iterator
        if path.is_file() and path.suffix.lower() in INPUT_EXTENSIONS
    ]
    return sorted(files)


def prompt_extensions_for_folder(folder: Path, files: list[Path]) -> list[Path]:
    """Ask the user which source file extensions to include from a folder."""
    counts = Counter(path.suffix.lower() for path in files)
    choices = [
        (f"{ext} ({count} file{'s' if count != 1 else ''})", ext)
        for ext, count in sorted(counts.items())
    ]
    hint = " (space to toggle, enter to confirm)" if questionary is not None else ""
    selected = prompt_checkbox(
        f"Select file types to convert in '{folder}'{hint}:",
        choices,
        default_checked=True,
    )
    if not selected:
        return []
    allowed = set(selected)
    return [path for path in files if path.suffix.lower() in allowed]


def convert(source: Path, target: Path, target_format: str) -> None:
    """Convert one audio file with FFmpeg into target."""
    if not source.is_file():
        raise ValueError(f"file not found: {source}")
    if target.resolve() == source.resolve():
        raise ValueError(f"already {target_format}: {source}")

    target.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(source), "-vn"]
    if target_format == "mp3":
        command += ["-q:a", "2"]  # VBR, about 190 kbps
    command.append(str(target))

    subprocess.run(command, check=True)


def expand_inputs(
    paths: list[Path],
    recursive: bool,
    prompt_extensions: bool,
) -> tuple[list[tuple[Path, Optional[Path]]], int]:
    """Expand files and folders into (source, base_dir) pairs and missing count."""
    items: list[tuple[Path, Optional[Path]]] = []
    failed = 0

    for raw_path in paths:
        path = raw_path.expanduser()
        if path.is_file():
            items.append((path, None))
        elif path.is_dir():
            files = collect_audio_files(path, recursive=recursive)
            if not files:
                scope = "folder and subfolders" if recursive else "folder"
                print(f"warning: no supported audio files found in {scope}: {path}")
                continue
            if prompt_extensions:
                files = prompt_extensions_for_folder(path, files)
                if not files:
                    print(f"skipped: no file types selected in {path}")
                    continue
            for file_path in files:
                items.append((file_path, path))
        else:
            print(f"error: path not found: {raw_path}", file=sys.stderr)
            failed += 1

    return items, failed


def run_conversions(
    items: list[tuple[Path, Optional[Path]]],
    target_format: str,
    output_dir: Optional[Path],
    force: bool,
    interactive: bool,
) -> int:
    """Convert all resolved items and print a summary."""
    converted = 0
    skipped = 0
    failed = 0
    overwrite_policy: Optional[bool] = True if force else None

    for source, base_dir in items:
        target = resolve_target(source, target_format, output_dir, base_dir)

        if target.resolve() == source.resolve():
            print(f"skipped (already {target_format}): {source}")
            skipped += 1
            continue

        if target.exists() and overwrite_policy is not True:
            if overwrite_policy is False:
                print(f"skipped (exists): {target}")
                skipped += 1
                continue
            if interactive:
                action = prompt_select(
                    f"Output file already exists: {target}. Overwrite?",
                    [
                        ("Yes", "yes"),
                        ("No (skip)", "no"),
                        ("Yes to all", "yes_all"),
                        ("No to all (skip all)", "no_all"),
                    ],
                )
                if action == "no":
                    print(f"skipped (exists): {target}")
                    skipped += 1
                    continue
                if action == "no_all":
                    overwrite_policy = False
                    print(f"skipped (exists): {target}")
                    skipped += 1
                    continue
                if action == "yes_all":
                    overwrite_policy = True
            else:
                print(f"skipped (exists, use -f to overwrite): {target}")
                skipped += 1
                continue

        try:
            convert(source, target, target_format)
            print(f"converted: {target}")
            converted += 1
        except (ValueError, subprocess.CalledProcessError, OSError) as error:
            print(f"error: {source}: {error}", file=sys.stderr)
            failed += 1

    print(f"\nDone: {converted} converted, {skipped} skipped, {failed} failed.")
    return 1 if failed else 0


def prompt_interactive_inputs() -> tuple[list[Path], bool]:
    """Ask the user whether to convert specific files or an entire folder."""
    while True:
        action = prompt_select(
            "What would you like to do?",
            [
                ("Convert specific file(s)", "files"),
                ("Convert an entire folder", "folder"),
                ("Show CLI usage examples", "help"),
                ("Exit", "exit"),
            ],
        )
        if action == "help":
            print(f"\n{USAGE_EXAMPLES}")
            continue
        if action == "exit":
            return [], False

        if action == "folder":
            while True:
                raw = prompt_path("Folder path", only_directories=True)
                folder = Path(raw).expanduser() if raw else Path("")
                if raw and folder.is_dir():
                    break
                print(f"Folder not found: {raw!r}. Please try again.")
            recursive = prompt_confirm("Include subfolders?", default=False)
            return [folder], recursive

        # Specific file(s)
        paths: list[Path] = []
        print("\nEnter file path(s). You can paste multiple paths separated by spaces.")
        while True:
            raw = prompt_path("File path(s)" if not paths else "Add another file path (leave blank to continue)")
            if not raw:
                if paths:
                    break
                print("Please enter at least one file path.")
                continue
            parsed = parse_user_paths(raw)
            missing = [p for p in parsed if not p.is_file()]
            found = [p for p in parsed if p.is_file()]
            for m in missing:
                print(f"File not found: {m}")
            paths.extend(found)
            if paths and not prompt_confirm("Add more files?", default=False):
                break
        return paths, False


def run_interactive(
    initial_paths: list[Path],
    initial_format: Optional[str],
    initial_output: Optional[Path],
    initial_recursive: bool,
    force: bool,
) -> int:
    """Run the guided interactive workflow."""
    print("audioconv — Convert audio files with FFmpeg")
    print(f"Supported output formats: {', '.join(FORMATS)}")

    if initial_paths:
        paths = initial_paths
        recursive = initial_recursive
        has_folder = any(p.expanduser().is_dir() for p in paths)
        if has_folder and not recursive:
            recursive = prompt_confirm("Include subfolders?", default=False)
    else:
        paths, recursive = prompt_interactive_inputs()
        if not paths:
            return 0

    items, initial_failed = expand_inputs(
        paths,
        recursive=recursive,
        prompt_extensions=True,
    )
    if not items:
        print(f"\nDone: 0 converted, 0 skipped, {initial_failed} failed.")
        return 1 if initial_failed else 0

    target_format = initial_format
    if not target_format:
        target_format = prompt_select(
            "Convert to which format?",
            [(fmt.upper(), fmt) for fmt in FORMATS],
        )

    output_dir = initial_output
    if output_dir is None:
        dest_choice = prompt_select(
            "Where should converted files be saved?",
            [
                ("Same folder as originals", "same"),
                ("Choose a different output folder", "custom"),
            ],
        )
        if dest_choice == "custom":
            raw_out = prompt_path("Output folder path", only_directories=True)
            if raw_out:
                output_dir = Path(raw_out).expanduser()

    result = run_conversions(
        items,
        target_format=target_format,
        output_dir=output_dir,
        force=force,
        interactive=True,
    )
    return 1 if (result or initial_failed) else 0


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser with helpful descriptions and examples."""
    parser = argparse.ArgumentParser(
        prog="audioconv",
        description=(
            "Convert audio files or entire folders between formats using FFmpeg.\n"
            "Run 'audioconv' with no arguments to launch the interactive wizard."
        ),
        epilog=USAGE_EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        metavar="PATH",
        help="audio file(s) or folder(s) to convert",
    )
    parser.add_argument(
        "-t",
        "--to",
        choices=FORMATS,
        metavar="FORMAT",
        help=f"output format: {', '.join(FORMATS)}",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        metavar="DIR",
        help="save converted files to DIR instead of next to the originals",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="include subfolders when converting a folder",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="overwrite existing output files without asking",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="launch interactive prompts",
    )
    return parser


def main() -> int:
    """Parse arguments and run interactive or direct conversion mode."""
    parser = build_parser()
    args = parser.parse_args()

    if shutil.which("ffmpeg") is None:
        parser.error("ffmpeg is not installed or not on PATH")

    try:
        interactive = args.interactive or (not args.paths and not args.to)
        if interactive:
            return run_interactive(
                initial_paths=args.paths,
                initial_format=args.to,
                initial_output=args.output,
                initial_recursive=args.recursive,
                force=args.force,
            )

        if not args.paths:
            parser.error("please provide at least one file or folder (or run with no arguments for interactive mode)")
        if not args.to:
            if sys.stdin.isatty():
                return run_interactive(
                    initial_paths=args.paths,
                    initial_format=None,
                    initial_output=args.output,
                    initial_recursive=args.recursive,
                    force=args.force,
                )
            parser.error("the following argument is required: -t/--to")

        prompt_ext = sys.stdin.isatty() and any(
            p.expanduser().is_dir() for p in args.paths
        )
        items, initial_failed = expand_inputs(
            args.paths,
            recursive=args.recursive,
            prompt_extensions=prompt_ext,
        )
        if not items:
            print(f"\nDone: 0 converted, 0 skipped, {initial_failed} failed.")
            return 1 if initial_failed else 0

        result = run_conversions(
            items,
            target_format=args.to,
            output_dir=args.output,
            force=args.force,
            interactive=sys.stdin.isatty(),
        )
        return 1 if (result or initial_failed) else 0
    except KeyboardInterrupt:
        print("\nCancelled.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
