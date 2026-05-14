"""
Complete Dataset Setup for Helmet Detection
Creates sample dataset and trains YOLOv8 model

Usage:
    python setup_and_train.py
"""

import os
import sys
import zipfile
import tarfile
import requests
from pathlib import Path
import shutil
import random
from PIL import Image, ImageDraw
import numpy as np

# Configuration
DATASET_NAME = "helmet_dataset"
IMAGES_PER_CLASS = 150  # 150 helmet + 150 no_helmet = 300 total

def create_synthetic_images(output_dir, class_name, count):
    """Create synthetic helmet/no-helmet images for training demo."""
    output_dir = Path(output_dir)
    images_dir = output_dir / "images"
    labels_dir = output_dir / "labels"

    # Ensure directories exist
    images_dir.mkdir(parents=True, exist_ok=True)
    labels_dir.mkdir(parents=True, exist_ok=True)

    # Colors for helmet (green tint) vs no-helmet (red tint)
    if class_name == "helmet":
        color = (100, 200, 100)  # Greenish
        obj_color = (50, 150, 50)  # Helmet color
    else:
        color = (200, 100, 100)  # Redish
        obj_color = (200, 180, 160)  # Skin tone

    created = 0
    for i in range(count):
        # Create random size image (640x480 to 800x600)
        width = random.randint(640, 800)
        height = random.randint(480, 600)

        # Create image with random background
        bg_color = (random.randint(180, 240), random.randint(180, 240), random.randint(180, 240))
        img = Image.new('RGB', (width, height), bg_color)
        draw = ImageDraw.Draw(img)

        # Draw a simplified person/head shape
        # Head position (center region)
        head_x = random.randint(width // 4, 3 * width // 4)
        head_y = random.randint(height // 3, 2 * height // 3)
        head_size = random.randint(60, 120)

        if class_name == "helmet":
            # Draw helmet (rounded rectangle on head)
            helmet_left = head_x - head_size // 2
            helmet_top = head_y - head_size // 2 - head_size // 4
            helmet_right = head_x + head_size // 2
            helmet_bottom = head_y + head_size // 4

            # Helmet shape
            draw.ellipse([helmet_left - 10, helmet_top, helmet_right + 10, helmet_bottom + 30],
                        fill=obj_color, outline=(30, 80, 30), width=3)
            # Helmet rim
            draw.rectangle([helmet_left - 15, helmet_bottom, helmet_right + 15, helmet_bottom + 15],
                          fill=obj_color, outline=(30, 80, 30), width=2)
        else:
            # Draw head without helmet
            # Face oval
            draw.ellipse([head_x - head_size // 2, head_y - head_size // 2,
                        head_x + head_size // 2, head_y + head_size // 2],
                        fill=obj_color, outline=(150, 120, 100), width=2)

            # Body/shoulders suggestion
            shoulder_y = head_y + head_size // 2
            draw.arc([head_x - head_size, shoulder_y, head_x + head_size, shoulder_y + head_size],
                    0, 180, fill=obj_color, width=20)

        # Save image
        img_path = images_dir / f"{class_name}_{created:04d}.jpg"
        img.save(img_path, quality=85)

        # Create YOLO label
        # Class 0 = helmet, Class 1 = no_helmet
        class_id = 0 if class_name == "helmet" else 1

        # Normalized bbox (center_x, center_y, width, height)
        x_center = head_x / width
        y_center = head_y / height
        bbox_w = head_size / width
        bbox_h = head_size / height

        label_path = labels_dir / f"{class_name}_{created:04d}.txt"
        with open(label_path, 'w') as f:
            f.write(f"{class_id} {x_center:.6f} {y_center:.6f} {bbox_w:.6f} {bbox_h:.6f}\n")

        created += 1
        if created % 50 == 0:
            print(f"   Created {created} {class_name} images...")

    return created


def setup_dataset():
    """Setup dataset with synthetic images."""
    print("=" * 60)
    print("Helmet Detection Dataset Setup")
    print("=" * 60)

    base_dir = Path(__file__).parent
    dataset_dir = base_dir / "dataset"

    # Create directories
    for split in ["train", "val"]:
        for subdir in ["images", "labels"]:
            (dataset_dir / subdir / split).mkdir(parents=True, exist_ok=True)

    print("\n[1/2] Creating synthetic training dataset...")
    print("   This creates sample images for demonstration.")
    print("   For production, use real helmet detection datasets.")

    # Create training data (120 per class)
    print("\n   Creating training images...")
    train_helmet = create_synthetic_images(
        dataset_dir / "train", "helmet", 120)
    train_nohelmet = create_synthetic_images(
        dataset_dir / "train", "no_helmet", 120)
    print(f"   Training: {train_helmet} helmet + {train_nohelmet} no_helmet images")

    # Create validation data (30 per class)
    print("\n   Creating validation images...")
    val_helmet = create_synthetic_images(
        dataset_dir / "val", "helmet", 30)
    val_nohelmet = create_synthetic_images(
        dataset_dir / "val", "no_helmet", 30)
    print(f"   Validation: {val_helmet} helmet + {val_nohelmet} no_helmet images")

    # Update data.yaml
    data_yaml = dataset_dir / "data.yaml"
    yaml_content = """# YOLOv8 Helmet Detection Dataset
# Classes: helmet (0), no_helmet (1)

train: ./images/train
val: ./images/val

nc: 2
names: ["helmet", "no_helmet"]
"""
    with open(data_yaml, 'w') as f:
        f.write(yaml_content)

    print(f"\n   data.yaml updated: {data_yaml}")

    # Count totals
    train_images = len(list((dataset_dir / "images" / "train").glob("*.jpg")))
    val_images = len(list((dataset_dir / "images" / "val").glob("*.jpg")))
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

    return dataset_dir


def train_model(dataset_dir):
    """Train YOLOv8 model on the dataset."""
    print("\n[2/2] Training YOLOv8 model...")
    print("=" * 60)

    try:
        from ultralytics import YOLO
        import torch

        # Check GPU
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"  Device: {device}")
        if device == "cuda":
            print(f"  GPU: {torch.cuda.get_device_name(0)}")

        # Load pretrained model
        print("\n  Loading YOLOv8n.pt...")
        model = YOLO("yolov8n.pt")

        # Training configuration
        epochs = 30
        batch_size = 16
        img_size = 640

        print(f"\n  Training configuration:")
        print(f"    Epochs: {epochs}")
        print(f"    Batch size: {batch_size}")
        print(f"    Image size: {img_size}x{img_size}")

        # Train
        print("\n  Starting training...")
        results = model.train(
            data=str(dataset_dir / "data.yaml"),
            epochs=epochs,
            imgsz=img_size,
            batch=batch_size,
            device=device,
            project=str(Path(__file__).parent / "model"),
            name="helmet_detection",
            exist_ok=True,
            save=True,
            save_period=5,
            verbose=True,
            patience=10,
        )

        # Get best model path
        best_model = Path(__file__).parent / "model" / "helmet_detection" / "weights" / "best.pt"

        if best_model.exists():
            # Copy to model/best.pt
            final_model = Path(__file__).parent / "model" / "best.pt"
            shutil.copy(best_model, final_model)
            print(f"\n  Model saved to: {final_model}")
        else:
            # Try last.pt
            last_model = Path(__file__).parent / "model" / "helmet_detection" / "weights" / "last.pt"
            if last_model.exists():
                final_model = Path(__file__).parent / "model" / "best.pt"
                shutil.copy(last_model, final_model)
                print(f"\n  Model saved to: {final_model}")

        print("\n  Training complete!")
        return True

    except ImportError as e:
        print(f"\n  Error: Missing package - {e}")
        print("  Install with: pip install ultralytics torch")
        return False
    except Exception as e:
        print(f"\n  Training error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main function."""
    # Setup dataset
    dataset_dir = setup_dataset()

    # Train model
    success = train_model(dataset_dir)

    if success:
        print("\n" + "=" * 60)
        print("SUCCESS!")
        print("=" * 60)
        print("\nModel trained and ready at: model/best.pt")
        print("\nTo run the system:")
        print("  1. Backend: cd backend && python main.py")
        print("  2. Frontend: cd frontend && npm run dev")
    else:
        print("\n" + "=" * 60)
        print("Training incomplete")
        print("=" * 60)
        print("\nThe system still works with the pretrained model.")
        print("You can manually train later with:")
        print("  python train_model.py")


if __name__ == "__main__":
    main()