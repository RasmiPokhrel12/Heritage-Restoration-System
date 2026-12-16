import pytest

from preprocessing.merge_dataset import merge_split


def test_merge_split_preserves_same_name_files_and_is_repeatable(tmp_path):
    artifact_root = tmp_path / "Artifacts"
    monument_root = tmp_path / "Monuments"
    output_root = tmp_path / "combined"
    for root, content in ((artifact_root, b"artifact"), (monument_root, b"monument")):
        class_dir = root / "train" / "shared_class"
        class_dir.mkdir(parents=True)
        (class_dir / "image.npy").write_bytes(content)

    assert merge_split([artifact_root, monument_root], output_root, "train") == 2
    merged_class = output_root / "train" / "shared_class"
    assert (merged_class / "image.npy").read_bytes() == b"artifact"
    assert (merged_class / "Monuments__image.npy").read_bytes() == b"monument"

    assert merge_split([artifact_root, monument_root], output_root, "train") == 0
    assert len(list(merged_class.glob("*.npy"))) == 2


def test_merge_split_fails_when_split_is_missing(tmp_path):
    with pytest.raises(FileNotFoundError, match="No source folders found"):
        merge_split([tmp_path / "missing"], tmp_path / "combined", "train")
