import os
import shutil
from pathlib import Path

# Configurable staging destination (defaults to backend/data/browser_sandbox/uploads or ARTIFACT_DIR)
artifact_env = os.environ.get("ARTIFACT_DIR")
if artifact_env:
    uploads_dir = Path(artifact_env) / "browser_sandbox" / "uploads"
else:
    uploads_dir = Path(__file__).resolve().parent.parent / "data" / "browser_sandbox" / "uploads"
uploads_dir.mkdir(parents=True, exist_ok=True)

backend_dir = Path("backend")

# 1. shelf_test.jpg
src_img = backend_dir / "data" / "benchmark_retail_shelf" / "C1_P01_N1_S3_2_JPG.rf.2a4b6986fbf8a837c9fe2b639f688648.jpg"
if src_img.exists():
    shutil.copy(src_img, uploads_dir / "shelf_test.jpg")
    print("Staged shelf_test.jpg")

# 2. shelf_empty.jpg
src_empty = backend_dir / "data" / "independent_test_50" / "images" / "EMPTY_SHELF_BAY_CONTROL_001.jpg"
if src_empty.exists():
    shutil.copy(src_empty, uploads_dir / "shelf_empty.jpg")
    print("Staged shelf_empty.jpg")

# 3. genuine_retail_shelf_video.mp4 & test_shelf_video.mp4
src_vid = backend_dir / "data" / "uploads" / "genuine_retail_shelf_video.mp4"
if src_vid.exists():
    shutil.copy(src_vid, uploads_dir / "genuine_retail_shelf_video.mp4")
    shutil.copy(src_vid, uploads_dir / "test_shelf_video.mp4")
    print("Staged genuine_retail_shelf_video.mp4 and test_shelf_video.mp4")

# 4. invalid_upload.txt
(uploads_dir / "invalid_upload.txt").write_text("Invalid text payload for detection", encoding="utf-8")
print("Staged invalid_upload.txt")

for f in uploads_dir.iterdir():
    print(" -", f.name, f.stat().st_size, "bytes")
