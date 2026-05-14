"""
Dataset Setup Script for Helmet Detection
Downloads and organizes helmet dataset in YOLO format.

Usage:
    python setup_dataset.py
"""

import os
import sys
import zipfile
import requests
from pathlib import Path
import shutil

# Dataset URL (GitHub release or raw files)
DATASET_URL = "https://github.com/JarifulHassan/Helmet_detection/archive/refs/heads/main.zip"
DATASET_NAME = "Helmet_detection"

def download_dataset():
    """Download helmet dataset from GitHub."""
    base_dir = Path(__file__).parent
    dataset_dir = base_dir / "dataset"
    zip_path = base_dir / "temp_dataset.zip"

    print("=" * 60)
    print("Helmet Detection Dataset Setup")
    print("=" * 60)

    # Create dataset directories
    for subdir in ["images/train", "images/val", "labels/train", "labels/val"]:
        (dataset_dir / subdir).mkdir(parents=True, exist_ok=True)

    print("\n[1/3] Downloading dataset from GitHub...")
    print(f"   URL: {DATASET_URL}")

    try:
        # Download zip file
        response = requests.get(DATASET_URL, timeout=120)
        response.raise_for_status()

        with open(zip_path, 'wb') as f:
            f.write(response.content)

        print("   Download complete!")

        # Extract
        print("\n[2/3] Extracting dataset...")
        extract_dir = base_dir / "temp_extract"
        if extract_dir.exists():
            shutil.rmtree(extract_dir)

        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_dir)

        print("   Extraction complete!")

        # Find the extracted content
        extracted_main = extract_dir / f"{DATASET_NAME}-main"
        if not extracted_main.exists():
            # Try to find the extracted folder
            items = list(extract_dir.iterdir())
            if items:
                extracted_main = items[0]

        print(f"   Found: {extracted_main.name}")

        # Organize dataset
        print("\n[3/3] Organizing dataset...")

        # Walk through extracted content
        images_copied = 0
        labels_copied = 0

        for item in extracted_main.rglob("*"):
            if item.is_file():
                # Check if it's an image
                if item.suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp']:
                    # Determine if train or val based on path
                    if "train" in item.parent.name.lower():
                        dest = dataset_dir / "images" / "train" / item.name
                    elif "val" in item.parent.name.lower():
                        dest = dataset_dir / "images" / "val" / item.name
                    else:
                        # Check parent directory
                        if "train" in str(item).lower():
                            dest = dataset_dir / "images" / "train" / item.name
                        else:
                            dest = dataset_dir / "images" / "val" / item.name

                    shutil.copy2(item, dest)
                    images_copied += 1

                # Check if it's a label
                elif item.suffix.lower() == '.txt':
                    if "train" in item.parent.name.lower():
                        dest = dataset_dir / "labels" / "train" / item.name
                    elif "val" in item.parent.name.lower():
                        dest = dataset_dir / "labels" / "val" / item.name
                    else:
                        if "train" in str(item).lower():
                            dest = dataset_dir / "labels" / "train" / item.name
                        else:
                            dest = dataset_dir / "labels" / "val" / item.name

                    shutil.copy2(item, dest)
                    labels_copied += 1

        print(f"   Copied {images_copied} images and {labels_copied} labels")

        # Clean up
        shutil.rmtree(extract_dir)
        zip_path.unlink()

        print("\nDataset setup complete!")
        print(f"Location: {dataset_dir}")

        return True

    except requests.RequestException as e:
        print(f"\nError downloading dataset: {e}")
        print("\nAlternative: Manually download from:")
        print("  https://www.kaggle.com/datasets/andrewmvd/helmet-detection")
        print("\nOr use the GitHub repository:")
        print("  https://github.com/JarifulHassan/Helmet_detection")
        return False
    except Exception as e:
        print(f"\nError: {e}")
        return False


def update_data_yaml():
    """Update data.yaml with correct paths."""
    base_dir = Path(__file__).parent
    data_yaml = base_dir / "dataset" / "data.yaml"

    # Detect number of classes and names from labels
    labels_dir = base_dir / "dataset" / "labels" / "train"

    class_names = []
    if labels_dir.exists():
        for label_file in labels_dir.iterdir():
            if label_file.suffix == '.txt':
                with open(label_file, 'r') as f:
                    for line in f:
                        parts = line.strip().split()
                        if parts:
                            class_id = int(parts[0])
                            if class_id not in [0, 1]:
                                # Map to helmet/no_helmet
                                pass

    # Create data.yaml
    yaml_content = f"""# Dataset configuration for YOLOv8 helmet detection
# This file should be in the dataset/ directory

train: ./images/train
val: ./images/val

nc: 2
names: ["helmet", "no_helmet"]
"""

    with open(data_yaml, 'w') as f:
        f.write(yaml_content)

    print(f"Updated: {data_yaml}")


def count_dataset():
    """Count images in dataset."""
    base_dir = Path(__file__).parent
    dataset_dir = base_dir / "dataset"

    train_images = len(list((dataset_dir / "images" / "train").glob("*")))
    val_images = len(list((dataset_dir / "images" / "val").glob("*")))
    train_labels = len(list((dataset_dir / "labels" / "train").glob("*.txt")))
    val_labels = len(list((dataset_dir / "labels" / "val").glob("*.txt")))

    print("\n" + "=" * 60)
    print("Dataset Summary")
    print("=" * 60)
    print(f"  Training images: {train_images}")
    print(f"  Validation images: {val_images}")
    print(f"  Training labels: {train_labels}")
    print(f"  Validation labels: {val_labels}")
    print("=" * 60)


def main():
    """Main function."""
    success = download_dataset()

    if success:
        update_data_yaml()
        count_dataset()
        print("\n✓ Ready to train! Run: python train_model.py")
    else:
        print("\n✗ Dataset setup incomplete")
        print("\nManual setup instructions:")
        print("1. Download dataset from Kaggle or GitHub")
        print("2. Place images in dataset/images/train and dataset/images/val")
        print("3. Place YOLO labels (.txt) in dataset/labels/train and dataset/labels/val")
        print("4. Update dataset/data.yaml with correct paths")


if __name__ == "__main__":
    main()