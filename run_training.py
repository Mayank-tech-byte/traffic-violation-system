"""
Helmet Detection Model Training Script
Trains YOLOv8 on helmet/no-helmet dataset
"""

from ultralytics import YOLO
from pathlib import Path

# Configuration
EPOCHS = 20  # Reduced for stability
BATCH_SIZE = 8  # Reduced for stability
IMG_SIZE = 640

def main():
    base_dir = Path(__file__).parent
    model_dir = base_dir / "model"

    print("=" * 60)
    print("YOLOv8 Helmet Detection Training")
    print("=" * 60)

    # Load model
    print("\nLoading YOLOv8n.pt...")
    model = YOLO("yolov8n.pt")

    # Train
    print(f"\nTraining configuration:")
    print(f"  Epochs: {EPOCHS}")
    print(f"  Batch size: {BATCH_SIZE}")
    print(f"  Image size: {IMG_SIZE}")

    print("\nStarting training...")
    results = model.train(
        data=str(base_dir / "dataset" / "data.yaml"),
        epochs=EPOCHS,
        imgsz=IMG_SIZE,
        batch=BATCH_SIZE,
        device="cpu",
        project=str(model_dir),
        name="helmet_detection",
        exist_ok=True,
        save=True,
        save_period=5,
        verbose=True,
        workers=0,  # Single worker to avoid issues
        patience=5,
    )

    # Find and copy best model
    best_model = model_dir / "helmet_detection" / "weights" / "best.pt"
    if best_model.exists():
        final_model = model_dir / "best.pt"
        import shutil
        shutil.copy(best_model, final_model)
        print(f"\nModel saved to: {final_model}")
    else:
        last_model = model_dir / "helmet_detection" / "weights" / "last.pt"
        if last_model.exists():
            final_model = model_dir / "best.pt"
            shutil.copy(last_model, final_model)
            print(f"\nModel saved to: {final_model}")

    print("\nTraining complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()