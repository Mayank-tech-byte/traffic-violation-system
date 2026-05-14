"""
Training script for YOLOv8 helmet detection model.

This script trains a custom YOLOv8 model on a helmet detection dataset.
The dataset should be in YOLO format with images and labels folders.

Dataset Structure:
    dataset/
        images/
            train/
            val/
        labels/
            train/
            val/
        data.yaml

Usage:
    python train_model.py

Requirements:
    - ultralytics (pip install ultralytics)
    - Dataset in YOLO format
"""

import os
import sys
from pathlib import Path
from datetime import datetime

# Check if ultralytics is available
try:
    from ultralytics import YOLO
    import torch
except ImportError as e:
    print(f"Error: Missing required package - {e}")
    print("Please install: pip install ultralytics torch")
    sys.exit(1)


def check_dataset(dataset_path: Path) -> bool:
    """Check if dataset structure is valid."""
    required_paths = [
        dataset_path / "images" / "train",
        dataset_path / "images" / "val",
        dataset_path / "labels" / "train",
        dataset_path / "labels" / "val",
    ]

    for path in required_paths:
        if not path.exists():
            print(f"Warning: Missing directory {path}")
            return False

    return True


def count_images(images_dir: Path) -> int:
    """Count images in directory."""
    if not images_dir.exists():
        return 0
    extensions = {'.jpg', '.jpeg', '.png', '.bmp'}
    return sum(1 for f in images_dir.iterdir() if f.suffix.lower() in extensions)


def main():
    """Main training function."""
    # Paths - train_model.py is in project root, so parent is project root
    base_dir = Path(__file__).parent  # Changed from .parent.parent
    dataset_dir = base_dir / "dataset"
    model_dir = base_dir / "model"
    data_yaml = dataset_dir / "data.yaml"

    # Create model directory
    model_dir.mkdir(exist_ok=True, parents=True)

    print("=" * 60)
    print("YOLOv8 Helmet Detection Model Training")
    print("=" * 60)

    # Check dataset
    print("\nChecking dataset structure...")
    if not check_dataset(dataset_dir):
        print("\nDataset structure incomplete. Please set up:")
        print("  dataset/")
        print("    images/")
        print("      train/")
        print("      val/")
        print("    labels/")
        print("      train/")
        print("      val/")
        print("\nFor demonstration, we'll use pretrained yolov8n.pt")
        print("which can detect objects. You can later fine-tune with custom data.")
        use_pretrained = True
    else:
        train_count = count_images(dataset_dir / "images" / "train")
        val_count = count_images(dataset_dir / "images" / "val")
        print(f"Training images: {train_count}")
        print(f"Validation images: {val_count}")
        use_pretrained = train_count == 0

    # Training configuration
    epochs = int(os.getenv("EPOCHS", "50"))  # 50 epochs for CPU training (100 would take too long)
    imgsz = int(os.getenv("IMGSZ", "640"))
    batch = int(os.getenv("BATCH", "8"))  # Reduced batch size for CPU
    model_size = os.getenv("MODEL_SIZE", "yolov8s")  # Changed to yolov8s (small) for CPU compatibility

    print(f"\nTraining Configuration:")
    print(f"  Epochs: {epochs}")
    print(f"  Image Size: {imgsz}x{imgsz}")
    print(f"  Batch Size: {batch}")

    # Check GPU
    if torch.cuda.is_available():
        print(f"  GPU: {torch.cuda.get_device_name(0)}")
        device = "cuda"
    else:
        print("  GPU: Not available (using CPU)")
        device = "cpu"

    print("\n" + "-" * 60)

    try:
        # Load model
        print("\nLoading YOLOv8 model...")
        if use_pretrained:
            # Use pretrained model for demo (no custom dataset)
            model = YOLO(f"{model_size}.pt")
            print(f"Using pretrained {model_size}.pt (coco dataset)")
            print("\nTo train with custom helmet dataset:")
            print("1. Add images to dataset/images/train and dataset/images/val")
            print("2. Add YOLO format labels to dataset/labels/train and dataset/labels/val")
            print("3. Update dataset/data.yaml with correct paths")
            print("4. Run this script again")
        else:
            # Train with custom dataset
            model = YOLO(f"{model_size}.pt")  # Start from pretrained yolov8l

            print(f"\nStarting training with custom dataset...")
            print(f"Data config: {data_yaml}")

            # Train
            results = model.train(
                data=str(data_yaml),
                epochs=epochs,
                imgsz=imgsz,
                batch=batch,
                device=device,
                project=str(model_dir),
                name="helmet_detection",
                exist_ok=True,
                save=True,
                save_period=10,
                verbose=False,  # Reduce logging
                patience=15,  # Early stopping
                augment=True,
                amp=False,  # Disable amp for CPU
                optimizer="auto",
                plots=False,  # Disable plots to save memory
            )

            # Get best model path
            best_model_path = model_dir / "helmet_detection" / "weights" / "best.pt"

            # Copy to model folder
            if best_model_path.exists():
                final_path = model_dir / "best.pt"
                import shutil
                shutil.copy(best_model_path, final_path)
                print(f"\nModel saved to: {final_path}")

            # Print metrics
            if hasattr(results, 'results_dict'):
                metrics = results.results_dict
                print("\n" + "=" * 60)
                print("Training Results:")
                print("=" * 60)
                for key, value in metrics.items():
                    if isinstance(value, (int, float)):
                        print(f"  {key}: {value:.4f}")

        print("\n" + "=" * 60)
        print("Training Complete!")
        print("=" * 60)

        # Validation
        if not use_pretrained and best_model_path.exists():
            print("\nRunning validation...")
            val_model = YOLO(str(best_model_path))
            val_results = val_model.val(data=str(data_yaml), verbose=True)

    except Exception as e:
        print(f"\nError during training: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    print("\nDone!")


if __name__ == "__main__":
    main()