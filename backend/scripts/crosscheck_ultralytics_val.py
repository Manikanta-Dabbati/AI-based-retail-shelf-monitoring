import os
import shutil
from pathlib import Path
from ultralytics import YOLO

# 1. Prepare temporary test split with single class 0 labels for Ultralytics validation
temp_test_dir = Path("backend/data/temp_test_eval")
temp_img_dir = temp_test_dir / "images"
temp_lbl_dir = temp_test_dir / "labels"
temp_img_dir.mkdir(parents=True, exist_ok=True)
temp_lbl_dir.mkdir(parents=True, exist_ok=True)

src_test_dir = Path("backend/data/benchmark_retail_shelf")
test_imgs = sorted(list(src_test_dir.glob("*.jpg")))

for img_p in test_imgs:
    # Symlink or copy image
    dest_img = temp_img_dir / img_p.name
    if not dest_img.exists():
        shutil.copy2(img_p, dest_img)

    # Convert label to class 0
    src_lbl = img_p.with_suffix(".txt")
    dest_lbl = temp_lbl_dir / src_lbl.name
    lines = src_lbl.read_text(encoding="utf-8").splitlines()
    converted = []
    for l in lines:
        parts = l.strip().split()
        if len(parts) >= 5:
            converted.append(f"0 {parts[1]} {parts[2]} {parts[3]} {parts[4]}")
    dest_lbl.write_text("\n".join(converted) + "\n", encoding="utf-8")

yaml_content = f"""path: "{temp_test_dir.resolve().as_posix()}"
train: "images"
val: "images"
nc: 1
names:
  0: product_facing
"""
yaml_path = temp_test_dir / "test_data.yaml"
yaml_path.write_text(yaml_content, encoding="utf-8")

print(f"Prepared {len(test_imgs)} test images in {temp_test_dir}")

# 2. Run Ultralytics model.val on the test images
model_retail = YOLO("backend/weights/retail_product_facing_best.pt")
print("\n--- Ultralytics official model.val on Custom Retail Model (Test Set) ---")
metrics_retail = model_retail.val(data=str(yaml_path), split="val", device="cpu", verbose=True)

print("\n--- Ultralytics official model.val on Baseline COCO Model (Test Set) ---")
model_coco = YOLO("backend/weights/yolov8n.pt")
metrics_coco = model_coco.val(data=str(yaml_path), split="val", device="cpu", verbose=True)

print("\n=== ULTRALYTICS OFFICIAL TEST BENCHMARK COMPARISON ===")
print("Retail Model:")
print(f"  Precision: {metrics_retail.results_dict.get('metrics/precision(B)', 0):.4f}")
print(f"  Recall:    {metrics_retail.results_dict.get('metrics/recall(B)', 0):.4f}")
print(f"  mAP50:     {metrics_retail.results_dict.get('metrics/mAP50(B)', 0):.4f}")
print(f"  mAP50-95:  {metrics_retail.results_dict.get('metrics/mAP50-95(B)', 0):.4f}")

print("COCO Model:")
print(f"  Precision: {metrics_coco.results_dict.get('metrics/precision(B)', 0):.4f}")
print(f"  Recall:    {metrics_coco.results_dict.get('metrics/recall(B)', 0):.4f}")
print(f"  mAP50:     {metrics_coco.results_dict.get('metrics/mAP50(B)', 0):.4f}")
print(f"  mAP50-95:  {metrics_coco.results_dict.get('metrics/mAP50-95(B)', 0):.4f}")

# Clean up temporary test directory
shutil.rmtree(temp_test_dir, ignore_errors=True)
print("\nCleaned up temporary test directory.")
