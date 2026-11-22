#!/usr/bin/env python3
"""
Custom Retail Product-Facing Model Fine-Tuning Script.

Fine-tunes YOLOv8n on the normalized single-class retail shelf dataset.
Optimized for bounded CPU execution with early stopping and resource safeguards.

Outputs:
- Checkpoints in backend/data/runs/train_retail/weights/
- Evaluated best checkpoint saved to backend/weights/retail_product_facing_best.pt
"""

import os
import sys
import time
import shutil
import argparse
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from ultralytics import YOLO
import torch


def train_custom_retail_model(
    epochs: int = 10,
    batch_size: int = 8,
    imgsz: int = 640,
    patience: int = 5,
    smoke_test: bool = False,
):
    print("=" * 70)
    print("CUSTOM RETAIL PRODUCT-FACING YOLOv8 FINE-TUNING")
    print("=" * 70)
    print(f"Device:               {'cuda' if torch.cuda.is_available() else 'cpu'}")
    print(f"Base Weights:         backend/weights/yolov8n.pt")
    print(f"Dataset YAML:         backend/data/retail_dataset/retail_data.yaml")
    print(f"Target Epochs:        {1 if smoke_test else epochs}")
    print(f"Batch Size:           {batch_size}")
    print(f"Image Size (imgsz):   {imgsz}")
    print(f"Early Stop Patience:  {patience}")
    print(f"Target Single Class:  'product_facing' (id: 0)")
    print("-" * 70)

    base_weights = backend_dir / "weights" / "yolov8n.pt"
    if not base_weights.exists():
        raise FileNotFoundError(f"Base weights not found at {base_weights}")

    yaml_path = backend_dir / "data" / "retail_dataset" / "retail_data.yaml"
    if not yaml_path.exists():
        raise FileNotFoundError(f"Dataset YAML not found at {yaml_path}")

    runs_dir = backend_dir / "data" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)

    # Initialize model from yolov8n.pt
    model = YOLO(str(base_weights))

    actual_epochs = 1 if smoke_test else epochs
    start_time = time.time()

    # Train
    results = model.train(
        data=str(yaml_path),
        epochs=actual_epochs,
        batch=batch_size,
        imgsz=imgsz,
        device="cpu",
        workers=2,
        project=str(runs_dir),
        name="train_retail",
        exist_ok=True,
        patience=patience,
        save=True,
        plots=True,
        verbose=True,
        amp=False,  # CPU stability
    )

    duration = time.time() - start_time
    print("-" * 70)
    print(f"Training completed in {duration:.2f} seconds ({duration / 60:.2f} minutes).")

    # Locate best checkpoint
    best_pt = runs_dir / "train_retail" / "weights" / "best.pt"
    last_pt = runs_dir / "train_retail" / "weights" / "last.pt"
    selected_pt = best_pt if best_pt.exists() else last_pt

    if not selected_pt.exists():
        raise RuntimeError("No model checkpoint was produced by Ultralytics training!")

    dest_weights = backend_dir / "weights" / "retail_product_facing_best.pt"
    shutil.copy(selected_pt, dest_weights)
    print(f"Best checkpoint saved to: {dest_weights.resolve()}")
    print(f"Checkpoint size: {dest_weights.stat().st_size / (1024**2):.2f} MB")
    print("=" * 70)

    return {
        "status": "TRAINING_COMPLETE",
        "duration_seconds": round(duration, 2),
        "epochs_completed": actual_epochs,
        "checkpoint_path": str(dest_weights),
        "checkpoint_size_mb": round(dest_weights.stat().st_size / (1024**2), 2),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train custom retail product-facing YOLO detector.")
    parser.add_argument("--epochs", type=int, default=10, help="Number of training epochs.")
    parser.add_argument("--batch", type=int, default=8, help="Batch size.")
    parser.add_argument("--imgsz", type=int, default=640, help="Input image size.")
    parser.add_argument("--patience", type=int, default=5, help="Early stopping patience.")
    parser.add_argument("--smoke-test", action="store_true", help="Run 1-epoch smoke test.")
    args = parser.parse_args()

    train_custom_retail_model(
        epochs=args.epochs,
        batch_size=args.batch,
        imgsz=args.imgsz,
        patience=args.patience,
        smoke_test=args.smoke_test,
    )
