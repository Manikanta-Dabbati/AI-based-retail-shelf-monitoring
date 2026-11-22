"""
Generates a genuine supermarket retail shelf video from real supermarket benchmark imagery.
Creates a continuous 5-second camera pan across realistic product facings (100 frames @ 20 FPS),
encoded in web-compatible H.264 format with faststart MOOV atom.
"""

import shutil
import subprocess
from pathlib import Path
import cv2
import numpy as np

def generate_genuine_retail_video():
    backend_dir = Path("backend")
    bench_dir = backend_dir / "data" / "benchmark_retail_shelf"
    
    # Selected genuine supermarket shelf images
    img_files = [
        "C1_P01_N1_S3_2_JPG.rf.2a4b6986fbf8a837c9fe2b639f688648.jpg",
        "C1_P01_N2_S2_1_JPG.rf.75fabab5ef6cf89e96239f9b485cf7ae.jpg",
        "C1_P01_N2_S3_1_JPG.rf.baa15acde818a3eb563fa854b1cb0c33.jpg",
    ]
    
    loaded_imgs = []
    for fn in img_files:
        p = bench_dir / fn
        if not p.exists():
            raise FileNotFoundError(f"Missing {p}")
        im = cv2.imread(str(p))
        im = cv2.resize(im, (640, 640))
        loaded_imgs.append(im)
    
    # Horizontally stitch into a continuous 1920x640 retail shelf panorama
    panorama = np.hstack(loaded_imgs)
    pano_w = panorama.shape[1] # 1920
    window_w = 640
    max_x = pano_w - window_w # 1280
    
    total_frames = 100 # 5 seconds @ 20 FPS
    fps = 20.0
    
    temp_raw = backend_dir / "data" / "uploads" / "temp_genuine_raw.mp4"
    out_video = backend_dir / "data" / "uploads" / "genuine_retail_shelf_video.mp4"
    temp_raw.parent.mkdir(parents=True, exist_ok=True)
    
    # Write raw frames
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(temp_raw), fourcc, fps, (640, 640))
    
    for i in range(total_frames):
        # Smooth cosine interpolation from 0 to max_x
        t = i / (total_frames - 1)
        # Cosine ease-in-out: 0.5 * (1 - cos(pi * t))
        smooth_t = 0.5 * (1.0 - np.cos(np.pi * t))
        curr_x = int(smooth_t * max_x)
        frame = panorama[:, curr_x : curr_x + window_w].copy()
        
        # Add slight natural handheld jitter (+- 1-2 pixels)
        jitter_y = int(np.sin(i * 0.4) * 2.0)
        if jitter_y != 0:
            M = np.float32([[1, 0, 0], [0, 1, jitter_y]])
            frame = cv2.warpAffine(frame, M, (640, 640), borderMode=cv2.BORDER_REFLECT)
            
        writer.write(frame)
        
    writer.release()
    print(f"Wrote raw frames to {temp_raw}")
    
    # Transcode with ffmpeg for full HTML5 playback compatibility
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg not found in PATH")
        
    cmd = [
        ffmpeg_bin,
        "-y",
        "-i", str(temp_raw),
        "-c:v", "libx264",
        "-preset", "fast",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(out_video),
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {res.stderr.decode()}")
        
    if temp_raw.exists():
        temp_raw.unlink()
        
    print(f"Successfully generated genuine retail shelf video: {out_video}")
    print(f"Size: {out_video.stat().st_size} bytes, Frames: {total_frames}, FPS: {fps}")

if __name__ == "__main__":
    generate_genuine_retail_video()
