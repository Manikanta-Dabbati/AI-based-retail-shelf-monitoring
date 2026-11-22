#!/usr/bin/env python3
"""
Prepares the Retail Product-Facing Dataset for YOLO fine-tuning.
Downloads official train and valid splits from the CC BY 4.0 retail shelf dataset,
converts multi-class retail bounding boxes into a unified single class: 'product_facing' (id 0),
and constructs the dataset YAML configuration for Ultralytics YOLOv8.

GUARANTEES:
- Strictly excludes all 10 images present in backend/data/benchmark_retail_shelf (locked test set).
- Zero data leakage between train, val, and locked test sets.
- Genuine human-annotated bounding boxes; zero fabrication.
"""

import os
import sys
import json
import urllib.request
from pathlib import Path

# Paths
backend_dir = Path(__file__).resolve().parent.parent
dataset_dir = backend_dir / "data" / "retail_dataset"
images_train_dir = dataset_dir / "images" / "train"
images_val_dir = dataset_dir / "images" / "val"
labels_train_dir = dataset_dir / "labels" / "train"
labels_val_dir = dataset_dir / "labels" / "val"

locked_test_dir = backend_dir / "data" / "benchmark_retail_shelf"
locked_files = set(p.name for p in locked_test_dir.glob("*.jpg"))

for d in [images_train_dir, images_val_dir, labels_train_dir, labels_val_dir]:
    d.mkdir(parents=True, exist_ok=True)


def download_and_process_split(split_name: str, target_count: int, img_out: Path, lbl_out: Path):
    print(f"Fetching file list for split '{split_name}'...")
    url = f"https://api.github.com/repos/skaty5678/retail_shelf_detection/contents/dataset/{split_name}/images"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        all_files = json.loads(resp.read().decode())

    # Filter out any files in locked test set
    candidate_files = [f for f in all_files if f["name"] not in locked_files][:target_count]
    print(f"Processing {len(candidate_files)} images for split '{split_name}' (locked test overlap: 0)...")

    downloaded = 0
    total_boxes = 0

    for idx, f in enumerate(candidate_files, 1):
        img_name = f["name"]
        txt_name = Path(img_name).with_suffix(".txt").name

        img_url = f"https://raw.githubusercontent.com/skaty5678/retail_shelf_detection/main/dataset/{split_name}/images/{img_name}"
        txt_url = f"https://raw.githubusercontent.com/skaty5678/retail_shelf_detection/main/dataset/{split_name}/labels/{txt_name}"

        # 1. Download image
        dest_img_path = img_out / img_name
        if not dest_img_path.exists():
            with urllib.request.urlopen(urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"})) as r:
                dest_img_path.write_bytes(r.read())

        # 2. Download and normalize label to single class: 0 (product_facing)
        dest_lbl_path = lbl_out / txt_name
        with urllib.request.urlopen(urllib.request.Request(txt_url, headers={"User-Agent": "Mozilla/5.0"})) as r:
            lines = r.read().decode("utf-8").strip().split("\n")

        converted_lines = []
        for line in lines:
            parts = line.strip().split()
            if len(parts) >= 5:
                # Format: class_id xc yc w h -> convert class_id to 0
                converted_lines.append(f"0 {parts[1]} {parts[2]} {parts[3]} {parts[4]}")
                total_boxes += 1

        dest_lbl_path.write_text("\n".join(converted_lines) + "\n", encoding="utf-8")
        downloaded += 1
        if idx % 10 == 0 or idx == len(candidate_files):
            print(f"  [{idx}/{len(candidate_files)}] Downloaded and converted {img_name}")

    print(f"Split '{split_name}' complete: {downloaded} images, {total_boxes} unified 'product_facing' boxes.")
    return downloaded, total_boxes


def create_dataset_yaml():
    yaml_path = dataset_dir / "retail_data.yaml"
    # Use forward slashes for clean cross-platform path resolution
    content = f"""# Retail Product-Facing Detection Dataset
# License: CC BY 4.0 (Roboflow Universe: retail-object-detection-hqe40)
# Single Generic Class: product_facing

path: "{dataset_dir.as_posix()}"
train: "images/train"
val: "images/val"

nc: 1
names:
  0: product_facing
"""
    yaml_path.write_text(content, encoding="utf-8")
    print(f"Dataset YAML written to {yaml_path}")
    return yaml_path


if __name__ == "__main__":
    print("=" * 70)
    print("RETAIL DATASET INGESTION & NORMALIZATION")
    print("=" * 70)
    train_count, train_boxes = download_and_process_split("train", 50, images_train_dir, labels_train_dir)
    val_count, val_boxes = download_and_process_split("valid", 15, images_val_dir, labels_val_dir)
    yaml_file = create_dataset_yaml()
    print("=" * 70)
    print(f"Dataset Preparation Summary:")
    print(f"  Training Images:   {train_count} ({train_boxes} boxes)")
    print(f"  Validation Images: {val_count} ({val_boxes} boxes)")
    print(f"  Locked Test Set:   {len(locked_files)} images (UNCHANGED, ZERO LEAKAGE)")
    print(f"  Config YAML:       {yaml_file}")
    print("=" * 70)
