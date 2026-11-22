import os
import hashlib
from pathlib import Path
from collections import Counter
import cv2
import numpy as np

def file_hash(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def average_hash(img: np.ndarray, hash_size: int = 8) -> int:
    """Computes a perceptual average hash of an image."""
    resized = cv2.resize(img, (hash_size, hash_size), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    avg = gray.mean()
    diff = gray > avg
    # Convert bool array to integer bit representation
    return sum([2 ** i for (i, v) in enumerate(diff.flatten()) if v])

def hamming_distance(h1: int, h2: int) -> int:
    return bin(h1 ^ h2).count('1')

train_img_dir = Path("backend/data/retail_dataset/images/train")
train_lbl_dir = Path("backend/data/retail_dataset/labels/train")
val_img_dir = Path("backend/data/retail_dataset/images/val")
val_lbl_dir = Path("backend/data/retail_dataset/labels/val")
test_img_dir = Path("backend/data/benchmark_retail_shelf")

train_imgs = sorted(list(train_img_dir.glob("*.jpg")))
val_imgs = sorted(list(val_img_dir.glob("*.jpg")))
test_imgs = sorted(list(test_img_dir.glob("*.jpg")))

print(f"=== DATASET IMAGE COUNTS ===")
print(f"Train images:      {len(train_imgs)}")
print(f"Validation images: {len(val_imgs)}")
print(f"Test images:       {len(test_imgs)}")

def audit_split(img_list, lbl_dir, split_name):
    total_boxes = 0
    classes = Counter()
    missing_labels = 0
    corrupt_boxes = 0

    for img_p in img_list:
        lbl_p = (lbl_dir / img_p.with_suffix(".txt").name) if lbl_dir else img_p.with_suffix(".txt")
        if not lbl_p.exists():
            missing_labels += 1
            continue
        lines = [l.strip() for l in lbl_p.read_text(encoding="utf-8").splitlines() if l.strip()]
        total_boxes += len(lines)
        for l in lines:
            parts = l.split()
            if len(parts) >= 5:
                cls_id = int(parts[0])
                classes[cls_id] += 1
                xc, yc, w, h = map(float, parts[1:5])
                if not (0.0 <= xc <= 1.0 and 0.0 <= yc <= 1.0 and 0.0 < w <= 1.0 and 0.0 < h <= 1.0):
                    corrupt_boxes += 1
            else:
                corrupt_boxes += 1
    print(f"\n--- {split_name} Split ---")
    print(f"Total boxes: {total_boxes}")
    print(f"Missing labels: {missing_labels}")
    print(f"Corrupt boxes: {corrupt_boxes}")
    print(f"Class distribution: {dict(classes)}")
    return total_boxes

train_boxes = audit_split(train_imgs, train_lbl_dir, "Train")
val_boxes = audit_split(val_imgs, val_lbl_dir, "Validation")
test_boxes = audit_split(test_imgs, None, "Test (Held-Out Benchmark)")

# Check exact hash matches across splits
print(f"\n=== EXACT SHA-256 HASH LEAKAGE AUDIT ===")
train_hashes = {img: file_hash(img) for img in train_imgs}
val_hashes = {img: file_hash(img) for img in val_imgs}
test_hashes = {img: file_hash(img) for img in test_imgs}

train_hash_set = set(train_hashes.values())
val_hash_set = set(val_hashes.values())
test_hash_set = set(test_hashes.values())

train_val_exact = train_hash_set.intersection(val_hash_set)
train_test_exact = train_hash_set.intersection(test_hash_set)
val_test_exact = val_hash_set.intersection(test_hash_set)

print(f"Exact Train <-> Val overlaps:  {len(train_val_exact)}")
print(f"Exact Train <-> Test overlaps: {len(train_test_exact)}")
print(f"Exact Val   <-> Test overlaps: {len(val_test_exact)}")

# Perceptual hash similarity check (Hamming distance <= 5 implies near-duplicate / identical scene)
print(f"\n=== PERCEPTUAL HASH SIMILARITY AUDIT (d <= 5) ===")
train_phash = {img: average_hash(cv2.imread(str(img))) for img in train_imgs}
val_phash = {img: average_hash(cv2.imread(str(img))) for img in val_imgs}
test_phash = {img: average_hash(cv2.imread(str(img))) for img in test_imgs}

near_duplicates_train_test = []
for t_img, t_h in test_phash.items():
    for tr_img, tr_h in train_phash.items():
        dist = hamming_distance(t_h, tr_h)
        if dist <= 5:
            near_duplicates_train_test.append((t_img.name, tr_img.name, dist))

near_duplicates_val_test = []
for t_img, t_h in test_phash.items():
    for v_img, v_h in val_phash.items():
        dist = hamming_distance(t_h, v_h)
        if dist <= 5:
            near_duplicates_val_test.append((t_img.name, v_img.name, dist))

near_duplicates_train_val = []
for v_img, v_h in val_phash.items():
    for tr_img, tr_h in train_phash.items():
        dist = hamming_distance(v_h, tr_h)
        if dist <= 5:
            near_duplicates_train_val.append((v_img.name, tr_img.name, dist))

print(f"Near-duplicates between Test and Train: {len(near_duplicates_train_test)}")
for t_name, tr_name, d in near_duplicates_train_test:
    print(f"  Test: {t_name} <-> Train: {tr_name} (Hamming distance: {d})")

print(f"Near-duplicates between Test and Val:   {len(near_duplicates_val_test)}")
for t_name, v_name, d in near_duplicates_val_test:
    print(f"  Test: {t_name} <-> Val: {v_name} (Hamming distance: {d})")

print(f"Near-duplicates between Val and Train:  {len(near_duplicates_train_val)}")
for v_name, tr_name, d in near_duplicates_train_val:
    print(f"  Val: {v_name} <-> Train: {tr_name} (Hamming distance: {d})")
