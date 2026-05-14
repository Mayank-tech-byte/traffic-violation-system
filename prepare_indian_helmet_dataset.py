"""Prepare the Indian road helmet dataset for this app's two-class model."""
from __future__ import annotations

import shutil
from pathlib import Path


SOURCE_DIR = Path(
    r"C:\Users\mayan\.cache\kagglehub\datasets\aryanvaid13"
    r"\indian-helmet-detection-dataset\versions\1"
)
OUTPUT_DIR = Path(__file__).parent / "dataset_indian_helmet"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# Source dataset class IDs:
# 0 numberPlate, 1 faceWithNoHelmet, 2 faceWithGoodHelmet,
# 3 faceWithBadHelmet, 4 rider.
CLASS_REMAP = {
    1: 1,  # faceWithNoHelmet -> no_helmet
    2: 0,  # faceWithGoodHelmet -> helmet
    3: 0,  # faceWithBadHelmet -> helmet for this app's binary output
}


def convert_split(source_split: str, target_split: str) -> tuple[int, int]:
    source_images = SOURCE_DIR / source_split / "images"
    source_labels = SOURCE_DIR / source_split / "labels"
    target_images = OUTPUT_DIR / target_split / "images"
    target_labels = OUTPUT_DIR / target_split / "labels"
    target_images.mkdir(parents=True, exist_ok=True)
    target_labels.mkdir(parents=True, exist_ok=True)

    image_count = 0
    box_count = 0

    for image_path in source_images.iterdir():
        if image_path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue

        label_path = source_labels / f"{image_path.stem}.txt"
        converted_lines: list[str] = []

        if label_path.exists():
            for line in label_path.read_text(encoding="utf-8").splitlines():
                parts = line.strip().split()
                if len(parts) != 5:
                    continue
                source_class = int(float(parts[0]))
                if source_class not in CLASS_REMAP:
                    continue
                converted_lines.append(
                    " ".join([str(CLASS_REMAP[source_class]), *parts[1:]])
                )

        if not converted_lines:
            continue

        shutil.copy2(image_path, target_images / image_path.name)
        (target_labels / f"{image_path.stem}.txt").write_text(
            "\n".join(converted_lines) + "\n",
            encoding="utf-8",
        )
        image_count += 1
        box_count += len(converted_lines)

    return image_count, box_count


def main() -> None:
    if not SOURCE_DIR.exists():
        raise FileNotFoundError(f"Dataset source not found: {SOURCE_DIR}")

    OUTPUT_DIR.mkdir(exist_ok=True)
    train_images, train_boxes = convert_split("train", "train")
    val_images, val_boxes = convert_split("valid", "val")

    data_yaml = OUTPUT_DIR / "data.yaml"
    data_yaml.write_text(
        "\n".join(
            [
                f"path: {OUTPUT_DIR.as_posix()}",
                "train: train/images",
                "val: val/images",
                "nc: 2",
                "names: ['helmet', 'no_helmet']",
                "",
            ]
        ),
        encoding="utf-8",
    )

    print(f"Prepared dataset: {OUTPUT_DIR}")
    print(f"train: {train_images} images, {train_boxes} boxes")
    print(f"val: {val_images} images, {val_boxes} boxes")
    print(f"data: {data_yaml}")


if __name__ == "__main__":
    main()
