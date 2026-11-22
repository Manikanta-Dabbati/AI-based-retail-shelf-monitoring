import json
import hashlib
from pathlib import Path

def hash_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

print("=" * 80)
print("AUDITING ALL BENCHMARK DATASETS AND JSON RESULTS")
print("=" * 80)

# 1. Audit backend/data/benchmark_retail_shelf
bench_dir = Path("backend/data/benchmark_retail_shelf")
jpgs = sorted(list(bench_dir.glob("*.jpg")))
txts = sorted(list(bench_dir.glob("*.txt")))

print(f"\n1. Directory: {bench_dir}")
print(f"   Found {len(jpgs)} JPG images and {len(txts)} TXT label files.")

total_gt_labels = 0
for jpg in jpgs:
    txt = jpg.with_suffix(".txt")
    if txt.exists():
        lines = [line.strip() for line in txt.read_text(encoding="utf-8").splitlines() if line.strip()]
        total_gt_labels += len(lines)
        print(f"   - {jpg.name[:35]}... | Hash: {hash_file(jpg)[:12]}... | GT Boxes: {len(lines)}")
    else:
        print(f"   - {jpg.name[:35]}... | Hash: {hash_file(jpg)[:12]}... | NO TXT FOUND!")

print(f"   Total Ground-Truth Boxes across {len(jpgs)} images: {total_gt_labels}")

# 2. Check JSON file: backend/data/custom_retail_benchmark_results.json
p_json = Path("backend/data/custom_retail_benchmark_results.json")
if p_json.exists():
    data = json.loads(p_json.read_text(encoding="utf-8"))
    raw = data.get("raw_pipeline", {})
    per_img = raw.get("per_image", [])
    print(f"\n2. JSON File: {p_json}")
    print(f"   JSON reported Total GT: {raw.get('total_gt')}, Total Preds: {raw.get('total_preds')}, Count MAE: {raw.get('count_mae')}")
    print(f"   Number of per-image entries in JSON: {len(per_img)}")
    
    gt_sum = sum(x["gt_count"] for x in per_img)
    pred_sum = sum(x["pred_count"] for x in per_img)
    err_sum = sum(x["count_error"] for x in per_img)
    tp_sum = sum(x["tp"] for x in per_img)
    fp_sum = sum(x["fp"] for x in per_img)
    fn_sum = sum(x["fn"] for x in per_img)
    print(f"   Sum of per-image GT: {gt_sum}, Pred: {pred_sum}, Count Error: {err_sum}")
    print(f"   Sum of per-image TP: {tp_sum}, FP: {fp_sum}, FN: {fn_sum}")
    print(f"   Calculated Precision: {tp_sum / pred_sum:.4f}, Recall: {tp_sum / gt_sum:.4f}, MAE: {err_sum / len(per_img):.4f}")

    # Check excluding C1_P03_N1_S3_1 (the perspective outlier with 33 FN)
    other_9 = [x for x in per_img if "C1_P03_N1_S3_1" not in x["image"]]
    print(f"\n   --- Sub-analysis of the other 9 images (excluding C1_P03_N1_S3_1) ---")
    other_gt = sum(x["gt_count"] for x in other_9)
    other_pred = sum(x["pred_count"] for x in other_9)
    other_tp = sum(x["tp"] for x in other_9)
    other_fp = sum(x["fp"] for x in other_9)
    other_fn = sum(x["fn"] for x in other_9)
    other_err = sum(x["count_error"] for x in other_9)
    print(f"   Images: {len(other_9)}")
    print(f"   GT sum: {other_gt} (335 - 45 = 290)")
    print(f"   TP sum: {other_tp} ({other_tp}/{other_gt} = {other_tp / other_gt * 100:.2f}% recall!)")
    print(f"   FN sum: {other_fn} (Only 4 misses across 9 images!)")
    print(f"   Count Error sum: {other_err} (78 - 3 = 75)")
    print(f"   9-image MAE: {other_err / len(other_9):.2f}")

# 3. Check calibrated conf=0.50 JSON file
p_calib = Path("backend/data/benchmark_retail_shelf_calibrated_conf50.json")
if p_calib.exists():
    cdata = json.loads(p_calib.read_text(encoding="utf-8"))
    craw = cdata.get("raw_pipeline", {})
    c_per_img = craw.get("per_image", [])
    print(f"\n3. Calibrated JSON File: {p_calib}")
    print(f"   Reported Total GT: {craw.get('total_gt')}, Total Preds: {craw.get('total_preds')}, Count MAE: {craw.get('count_mae')}")
    c_err_sum = sum(x["count_error"] for x in c_per_img)
    c_tp = sum(x["tp"] for x in c_per_img)
    c_fp = sum(x["fp"] for x in c_per_img)
    c_fn = sum(x["fn"] for x in c_per_img)
    print(f"   Sum error: {c_err_sum}, MAE: {c_err_sum / len(c_per_img):.2f}, TP: {c_tp}, FP: {c_fp}, FN: {c_fn}")

print("=" * 80)
