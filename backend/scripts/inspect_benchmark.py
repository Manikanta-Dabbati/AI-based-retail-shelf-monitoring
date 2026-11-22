import json
from pathlib import Path

p = Path("backend/data/custom_retail_benchmark_results.json")
if not p.exists():
    print("File not found:", p)
    exit(1)

data = json.loads(p.read_text(encoding="utf-8"))
raw = data.get("raw_pipeline", {})

print("=== RAW PIPELINE SUMMARY IN JSON ===")
for k in [
    "precision", "recall", "f1_score", "map50", "map50_95",
    "count_mae", "count_rmse", "true_positives", "false_positives",
    "false_negatives", "total_gt", "total_preds"
]:
    print(f"  {k}: {raw.get(k)}")

per_img = raw.get("per_image", [])
sum_gt = sum(r["gt_count"] for r in per_img)
sum_pred = sum(r["pred_count"] for r in per_img)
sum_tp = sum(r["tp"] for r in per_img)
sum_fp = sum(r["fp"] for r in per_img)
sum_fn = sum(r["fn"] for r in per_img)

print("\n=== PER-IMAGE ARRAY SUMS IN JSON ===")
print(f"  Sum GT:   {sum_gt}")
print(f"  Sum Pred: {sum_pred}")
print(f"  Sum TP:   {sum_tp}")
print(f"  Sum FP:   {sum_fp}")
print(f"  Sum FN:   {sum_fn}")

print("\n=== PER-IMAGE DETAILS IN JSON ===")
for idx, r in enumerate(per_img):
    img_name = r["image"]
    print(f"  [{idx}] {img_name[:40]}... GT={r['gt_count']:2d} | Pred={r['pred_count']:2d} | TP={r['tp']:2d} | FP={r['fp']:2d} | FN={r['fn']:2d} | Err={r['count_error']:2d}")
