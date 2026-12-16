"""Merge normalized Artifacts and Monuments splits without losing name collisions."""
import filecmp
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
SOURCE_ROOTS = (
    BASE_DIR / "dataset" / "final" / "Artifacts",
    BASE_DIR / "dataset" / "final" / "Monuments",
)
OUTPUT_ROOT = BASE_DIR / "dataset" / "final_combined"
SPLITS = ("train", "val", "test")


def _same_file(first: Path, second: Path) -> bool:
    return second.is_file() and filecmp.cmp(first, second, shallow=False)


def _destination_for(source: Path, destination_dir: Path, source_name: str) -> Path:
    destination = destination_dir / source.name
    if not destination.exists() or _same_file(source, destination):
        return destination

    stem, suffix = source.stem, source.suffix
    candidate = destination_dir / f"{source_name}__{stem}{suffix}"
    index = 2
    while candidate.exists() and not _same_file(source, candidate):
        candidate = destination_dir / f"{source_name}__{stem}_{index}{suffix}"
        index += 1
    return candidate


def merge_split(source_roots, output_root, split_name):
    """Merge a split, prefixing colliding filenames instead of overwriting them."""
    split_sources = [
        (Path(source_root), Path(source_root) / split_name)
        for source_root in source_roots
        if (Path(source_root) / split_name).is_dir()
    ]
    if not split_sources:
        raise FileNotFoundError(
            f"No source folders found for '{split_name}'. Expected <source_root>/{split_name}."
        )

    copied = 0
    output_split = Path(output_root) / split_name
    for source_root, split_path in split_sources:
        for class_path in sorted(split_path.iterdir()):
            if not class_path.is_dir():
                continue

            destination_dir = output_split / class_path.name
            destination_dir.mkdir(parents=True, exist_ok=True)
            for source in sorted(class_path.iterdir()):
                if not source.is_file():
                    continue
                destination = _destination_for(source, destination_dir, source_root.name)
                if _same_file(source, destination):
                    continue
                shutil.copy2(source, destination)
                copied += 1

    print(f"{split_name}: merged {copied} files into {output_split}")
    return copied


def main() -> None:
    for split_name in SPLITS:
        merge_split(SOURCE_ROOTS, OUTPUT_ROOT, split_name)
    print(f"All splits merged into {OUTPUT_ROOT}")


if __name__ == "__main__":
    main()
