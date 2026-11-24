"""
OpenCV Image and Video Processing Service.

Provides preprocessing, lighting normalization (CLAHE), bounding box annotation,
analytical HUD banner rendering, and video frame extraction pipelines.
"""

import os
import shutil
import subprocess
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Union
import logging

logger = logging.getLogger(__name__)


class OpenCVImageProcessor:
    """
    OpenCV-based service for retail image and video processing.
    """

    # BGR Color Palette
    COLOR_TARGET = (50, 205, 50)       # Lime Green for target items
    COLOR_FOREIGN = (0, 165, 255)      # Orange for foreign/misplaced items
    COLOR_CRITICAL = (0, 0, 255)       # Red for empty / critical
    COLOR_PANEL_BG = (28, 25, 23)      # Dark Charcoal for HUD banner
    COLOR_TEXT = (255, 255, 255)       # White
    COLOR_EMPTY_BORDER = (80, 80, 240) # Coral / Red for empty slot boundaries
    COLOR_EMPTY_TINT = (60, 50, 220)   # Translucent shading for empty slot area
    COLOR_EMPTY_BADGE = (40, 30, 200)  # Badge background for empty slot pill

    @staticmethod
    def read_image_from_bytes(image_bytes: bytes) -> np.ndarray:
        """Decodes raw byte stream into OpenCV BGR numpy ndarray."""
        np_arr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Failed to decode image from provided byte buffer.")
        return img

    @staticmethod
    def read_image_from_file(file_path: Union[str, Path]) -> np.ndarray:
        """Reads an image from a filesystem path."""
        path_str = str(file_path)
        img = cv2.imread(path_str)
        if img is None:
            raise FileNotFoundError(f"Could not load image from: {path_str}")
        return img

    @staticmethod
    def enhance_shelf_lighting(image: np.ndarray) -> np.ndarray:
        """
        Enhances lighting and contrast in dim retail aisles using CLAHE
        (Contrast Limited Adaptive Histogram Equalization) on the Luminance channel.
        """
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        cl = clahe.apply(l_channel)
        merged = cv2.merge((cl, a_channel, b_channel))
        enhanced = cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
        return enhanced

    @staticmethod
    def _draw_dashed_line(
        img: np.ndarray,
        pt1: Tuple[int, int],
        pt2: Tuple[int, int],
        color: Tuple[int, int, int],
        thickness: int = 1,
        dash_len: int = 6,
    ):
        """Draws a dashed anti-aliased line between pt1 and pt2."""
        x1, y1 = pt1
        x2, y2 = pt2
        dist = float(np.hypot(x2 - x1, y2 - y1))
        if dist <= 0:
            return
        dashes = max(1, int(dist / dash_len))
        for i in range(0, dashes, 2):
            start = (int(x1 + (x2 - x1) * (i / dashes)), int(y1 + (y2 - y1) * (i / dashes)))
            end_idx = min(i + 1, dashes)
            end = (int(x1 + (x2 - x1) * (end_idx / dashes)), int(y1 + (y2 - y1) * (end_idx / dashes)))
            cv2.line(img, start, end, color, thickness, cv2.LINE_AA)

    @classmethod
    def _draw_dashed_rect(
        cls,
        img: np.ndarray,
        pt1: Tuple[int, int],
        pt2: Tuple[int, int],
        color: Tuple[int, int, int],
        thickness: int = 2,
        dash_len: int = 8,
    ):
        """Draws a dashed rectangle outline."""
        x1, y1 = pt1
        x2, y2 = pt2
        cls._draw_dashed_line(img, (x1, y1), (x2, y1), color, thickness, dash_len)
        cls._draw_dashed_line(img, (x2, y1), (x2, y2), color, thickness, dash_len)
        cls._draw_dashed_line(img, (x2, y2), (x1, y2), color, thickness, dash_len)
        cls._draw_dashed_line(img, (x1, y2), (x1, y1), color, thickness, dash_len)

    @classmethod
    def detect_empty_spaces(
        cls,
        image_shape: Tuple[int, int],
        detections: List[Dict[str, Any]],
        target_class: Optional[str] = None,
        min_gap_ratio: float = 1.25,
    ) -> List[Dict[str, Any]]:
        """
        Identifies empty space intervals and gaps on retail shelves between detected product facings.
        Estimates how many missing items could fit into each detected void.

        Args:
            image_shape: (height, width) of the source image.
            detections: List of detection dictionaries (x1, y1, x2, y2, confidence, class_name).
            target_class: Optional expected class name.
            min_gap_ratio: Ratio of gap_width / median_width required to qualify as empty space (default 1.25).

        Returns:
            List of empty space dictionaries:
            [{
                "x1": int, "y1": int, "x2": int, "y2": int,
                "gap_width": int,
                "estimated_missing": int,
                "row_index": int,
            }]
        """
        target_boxes = []
        for det in detections:
            cls_name = det.get("class_name", "").lower()
            is_target = (
                (target_class is None)
                or (cls_name == target_class.lower())
                or (cls_name == "product_facing")
            )
            if is_target:
                target_boxes.append(det)

        if len(target_boxes) < 2:
            return []

        # Calculate median dimensions of detected product facings
        widths = [max(1, int(d["x2"]) - int(d["x1"])) for d in target_boxes]
        heights = [max(1, int(d["y2"]) - int(d["y1"])) for d in target_boxes]
        median_w = float(np.median(widths))
        median_h = float(np.median(heights))

        if median_w <= 0 or median_h <= 0:
            return []

        # Cluster boxes into horizontal shelf tiers / rows
        # Sort by vertical center: (y1 + y2) / 2
        sorted_by_y = sorted(target_boxes, key=lambda b: (float(b["y1"]) + float(b["y2"])) / 2.0)
        rows: List[List[Dict[str, Any]]] = []

        for box in sorted_by_y:
            cy = (float(box["y1"]) + float(box["y2"])) / 2.0
            assigned = False
            for row in rows:
                row_cy = float(np.mean([(float(b["y1"]) + float(b["y2"])) / 2.0 for b in row]))
                # Boxes belong to same shelf row if vertical centers are within 0.55 * median_height
                if abs(cy - row_cy) < (0.55 * median_h):
                    row.append(box)
                    assigned = True
                    break
            if not assigned:
                rows.append([box])

        empty_spaces: List[Dict[str, Any]] = []

        for row_idx, row in enumerate(rows):
            if len(row) < 2:
                continue
            # Sort products in this shelf row from left to right
            row_sorted = sorted(row, key=lambda b: int(b["x1"]))

            for i in range(len(row_sorted) - 1):
                box_left = row_sorted[i]
                box_right = row_sorted[i + 1]

                gap_x1 = int(box_left["x2"])
                gap_x2 = int(box_right["x1"])
                gap_w = gap_x2 - gap_x1

                # If horizontal gap is at least 1.25x the median product width
                if gap_w >= (min_gap_ratio * median_w):
                    estimated_missing = max(1, int(round(gap_w / median_w)))
                    gap_y1 = max(0, int(min(float(box_left["y1"]), float(box_right["y1"]))))
                    gap_y2 = min(image_shape[0], int(max(float(box_left["y2"]), float(box_right["y2"]))))

                    empty_spaces.append({
                        "x1": gap_x1,
                        "y1": gap_y1,
                        "x2": gap_x2,
                        "y2": gap_y2,
                        "gap_width": gap_w,
                        "estimated_missing": estimated_missing,
                        "row_index": row_idx,
                    })

        return empty_spaces

    @classmethod
    def draw_empty_spaces(
        cls,
        image: np.ndarray,
        empty_spaces: List[Dict[str, Any]],
    ) -> np.ndarray:
        """
        Draws visual markers for empty shelf slots:
        - Semi-transparent tinted highlight in the void area
        - Dashed border outlining the missing space
        - Vertical slot demarcation lines for each estimated missing unit
        - Badge pill stating: "EMPTY (~N missing)"
        """
        if not empty_spaces:
            return image

        annotated = image.copy()
        h, w = image.shape[:2]

        # 1. Subtle tinted overlay for all empty spaces
        overlay = annotated.copy()
        for space in empty_spaces:
            x1, y1 = space["x1"], space["y1"]
            x2, y2 = space["x2"], space["y2"]
            cv2.rectangle(overlay, (x1, y1), (x2, y2), cls.COLOR_EMPTY_TINT, -1)
        cv2.addWeighted(overlay, 0.18, annotated, 0.82, 0, annotated)

        # 2. Draw dashed borders, internal slot dividers, and badges
        for space in empty_spaces:
            x1, y1 = space["x1"], space["y1"]
            x2, y2 = space["x2"], space["y2"]
            missing = space.get("estimated_missing", 1)
            gap_w = x2 - x1

            # Outer dashed rectangle
            cls._draw_dashed_rect(annotated, (x1, y1), (x2, y2), cls.COLOR_EMPTY_BORDER, thickness=2, dash_len=8)

            # Internal slot demarcation vertical dashed lines
            if missing > 1:
                slot_w = gap_w / float(missing)
                for k in range(1, missing):
                    div_x = int(x1 + k * slot_w)
                    cls._draw_dashed_line(annotated, (div_x, y1), (div_x, y2), cls.COLOR_EMPTY_BORDER, thickness=1, dash_len=5)

            # Badge pill label: "EMPTY (~N missing)"
            label = f"EMPTY (~{missing} missing)" if missing > 1 else "EMPTY (~1 missing)"
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.45
            (txt_w, txt_h), _ = cv2.getTextSize(label, font, font_scale, 1)

            # Center badge horizontally above/inside the slot
            badge_x1 = max(0, x1 + (gap_w - txt_w - 10) // 2)
            badge_y1 = max(0, y1 - txt_h - 8)
            badge_y2 = y1

            # If badge goes above image, put it inside top of slot
            if badge_y1 <= 0:
                badge_y1 = y1
                badge_y2 = y1 + txt_h + 8

            cv2.rectangle(annotated, (badge_x1, badge_y1), (badge_x1 + txt_w + 10, badge_y2), cls.COLOR_EMPTY_BADGE, cv2.FILLED)
            cv2.putText(
                annotated,
                label,
                (badge_x1 + 5, badge_y2 - 4),
                font,
                font_scale,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        return annotated

    @classmethod
    def draw_bounding_boxes(
        cls,
        image: np.ndarray,
        detections: List[Dict[str, Any]],
        target_class: Optional[str] = None,
        shelf_info: Optional[Dict[str, Any]] = None,
        draw_empty_spaces: bool = True,
    ) -> np.ndarray:
        """
        Draws bounding boxes, confidence tags, empty space voids, and the retail intelligence HUD header.

        Args:
            image: OpenCV BGR image array.
            detections: List of detection dictionaries (x1, y1, x2, y2, confidence, class_name).
            target_class: Optional expected class name to color green vs orange for foreign items.
            shelf_info: Metadata dictionary for HUD banner (shelf_location, capacity, occupancy_rate, status).
            draw_empty_spaces: Whether to detect and render empty shelf gaps with estimated missing items.

        Returns:
            Annotated OpenCV image array.
        """
        annotated = image.copy()
        target_detections = []
        foreign_detections = []

        # 1. Detect and render visual empty spaces / voids in the shelf gaps
        empty_spaces = []
        if draw_empty_spaces:
            empty_spaces = cls.detect_empty_spaces(
                image_shape=image.shape[:2],
                detections=detections,
                target_class=target_class,
            )
            if empty_spaces:
                annotated = cls.draw_empty_spaces(annotated, empty_spaces)

        # 2. Classify and draw each localized bounding box
        for det in detections:
            x1, y1, x2, y2 = int(det["x1"]), int(det["y1"]), int(det["x2"]), int(det["y2"])
            cls_name = det.get("class_name", "item")
            conf = det.get("confidence", 0.0)

            is_target = (target_class is None) or (cls_name.lower() == target_class.lower()) or (cls_name.lower() == "product_facing")
            if is_target:
                target_detections.append(det)
                box_color = cls.COLOR_TARGET
                badge_suffix = ""
            else:
                foreign_detections.append(det)
                box_color = cls.COLOR_FOREIGN
                badge_suffix = " (foreign)"

            # Rectangle border
            cv2.rectangle(annotated, (x1, y1), (x2, y2), box_color, 2, cv2.LINE_AA)

            # Badge with label and confidence percentage
            label = f"{cls_name} {int(conf * 100)}%{badge_suffix}"
            (txt_w, txt_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)

            badge_y1 = max(0, y1 - txt_h - 8)
            badge_y2 = y1
            cv2.rectangle(
                annotated,
                (x1, badge_y1),
                (x1 + txt_w + 10, badge_y2),
                box_color,
                cv2.FILLED,
            )

            text_color = (0, 0, 0) if is_target else (255, 255, 255)
            cv2.putText(
                annotated,
                label,
                (x1 + 5, y1 - 4),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                text_color,
                1,
                cv2.LINE_AA,
            )

        # 3. Render HUD Dashboard Header using target-facing count and empty slot summary
        if shelf_info:
            target_count = len(target_detections)
            foreign_count = len(foreign_detections)
            foreign_labels = [d.get("class_name", "foreign") for d in foreign_detections]
            empty_count = len(empty_spaces)
            estimated_missing = sum(s.get("estimated_missing", 1) for s in empty_spaces)
            annotated = cls._draw_hud_banner(
                annotated,
                shelf_info,
                detected_count=target_count,
                foreign_count=foreign_count,
                foreign_labels=foreign_labels,
                empty_spaces_count=empty_count,
                estimated_missing=estimated_missing,
            )

        return annotated

    # Alias
    annotate_detections = draw_bounding_boxes

    @classmethod
    def _draw_hud_banner(
        cls,
        image: np.ndarray,
        shelf_info: Dict[str, Any],
        detected_count: int,
        foreign_count: int = 0,
        foreign_labels: Optional[List[str]] = None,
        empty_spaces_count: int = 0,
        estimated_missing: int = 0,
    ) -> np.ndarray:
        """Renders an analytical banner at the top of the annotated image."""
        height, width = image.shape[:2]
        banner_height = 65

        overlay = image.copy()
        cv2.rectangle(overlay, (0, 0), (width, banner_height), cls.COLOR_PANEL_BG, -1)

        alpha = 0.85
        cv2.addWeighted(overlay, alpha, image, 1 - alpha, 0, image)
        cv2.line(image, (0, banner_height), (width, banner_height), (70, 70, 70), 2)

        shelf_loc = shelf_info.get("shelf_location") or shelf_info.get("shelf_code") or "RETAIL-BAY"
        capacity = shelf_info.get("capacity") or shelf_info.get("max_capacity") or 20
        mode_label = shelf_info.get("detection_mode", "AI").upper()
        is_video = bool(shelf_info.get("is_video", False))

        # Calculate visual scan occupancy directly from current frame/image observation
        # Do not present stale/prior bay stock occupancy as the current visual scan result
        scan_occupancy = round((detected_count / capacity * 100.0), 1) if capacity > 0 else 0.0

        if detected_count == 0:
            visual_status = "0 DETECTED"
            status_color = cls.COLOR_CRITICAL
        elif scan_occupancy < 30.0:
            visual_status = "LOW FACINGS"
            status_color = cls.COLOR_FOREIGN
        elif scan_occupancy > 100.0:
            visual_status = "OVERSTOCKED"
            status_color = cls.COLOR_FOREIGN
        else:
            visual_status = "STOCKED"
            status_color = cls.COLOR_TARGET

        media_tag = "VIDEO" if is_video else "IMAGE"
        header_text = f"RETAIL INTELLIGENCE | {shelf_loc} | {mode_label} {media_tag}"
        cv2.putText(image, header_text, (15, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.65, cls.COLOR_TEXT, 2, cv2.LINE_AA)

        cv2.circle(image, (width - 165, 22), 6, status_color, -1)
        cv2.putText(image, visual_status, (width - 150, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.55, status_color, 2, cv2.LINE_AA)

        # Distinguish frame-level count for video vs instantaneous scan for image
        facings_label = "Frame Facings" if is_video else "Visual Facings"
        phys_stock = shelf_info.get("current_stock")

        empty_str = ""
        if empty_spaces_count > 0:
            empty_str = f"  |  Empty Gaps: {empty_spaces_count} (~{estimated_missing} missing)"

        foreign_str = ""
        if foreign_count > 0:
            if foreign_labels:
                unique_labels = list(dict.fromkeys(foreign_labels))[:2]
                foreign_str = f"  |  Foreign: {foreign_count} ({', '.join(unique_labels)})"
            else:
                foreign_str = f"  |  Foreign: {foreign_count}"

        if phys_stock is not None:
            metrics_text = f"{facings_label}: {detected_count}/{capacity} ({scan_occupancy:.1f}%){empty_str}{foreign_str}  |  Store Physical Stock: {phys_stock} units"
        else:
            metrics_text = f"{facings_label}: {detected_count}/{capacity} items  |  Scan Fill: {scan_occupancy:.1f}%{empty_str}{foreign_str}"
        cv2.putText(image, metrics_text, (15, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (200, 200, 200), 1, cv2.LINE_AA)

        return image

    @classmethod
    def process_video_feed(
        cls,
        video_path: Union[str, Path],
        output_video_path: Union[str, Path],
        detector_func,
        shelf_info: Optional[Dict[str, Any]] = None,
        target_class: Optional[str] = None,
        sample_interval: int = 5,
    ) -> Dict[str, Any]:
        """
        Extracts frames from video, executes YOLO detection, draws bounding boxes,
        and saves the annotated video output.
        """
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise IOError(f"Could not open video file: {video_path}")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        orig_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        out_path = Path(output_video_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        out_fps = max(5.0, orig_fps / sample_interval)
        
        # Select browser-compatible codec (prefer H.264 / avc1 for HTML5 playback)
        fourcc = None
        codec_used = "mp4v"
        for candidate_codec in ["avc1", "H264", "mp4v"]:
            try:
                cand_fourcc = cv2.VideoWriter_fourcc(*candidate_codec)
                test_writer = cv2.VideoWriter(str(out_path), cand_fourcc, out_fps, (width, height))
                if test_writer.isOpened():
                    test_writer.release()
                    fourcc = cand_fourcc
                    codec_used = candidate_codec
                    break
            except Exception:
                continue

        if fourcc is None:
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            codec_used = "mp4v"

        writer = cv2.VideoWriter(str(out_path), fourcc, out_fps, (width, height))

        frames_processed = 0
        current_frame_idx = 0
        peak_class_counts: Dict[str, int] = {}
        target_counts_history: List[int] = []
        last_detections: List[Dict[str, Any]] = []

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                if current_frame_idx % sample_interval == 0:
                    inference = detector_func(frame)
                    last_detections = inference.get("detections", [])

                    # Tally per-frame class frequencies
                    frame_classes: Dict[str, int] = {}
                    for d in last_detections:
                        cls_name = d.get("class_name", "item")
                        frame_classes[cls_name] = frame_classes.get(cls_name, 0) + 1

                    # Track peak concurrent items seen simultaneously in a single frame
                    # This prevents multi-frame overcounting where the same physical object is counted N times
                    for cls_name, count in frame_classes.items():
                        if count > peak_class_counts.get(cls_name, 0):
                            peak_class_counts[cls_name] = count

                    if "target_count" in inference:
                        t_count = inference["target_count"]
                    elif target_class:
                        t_count = sum(1 for d in last_detections if d.get("class_name", "").lower() in (target_class.lower(), "product_facing"))
                    else:
                        t_count = len(last_detections)
                    target_counts_history.append(t_count)

                    annotated_frame = cls.draw_bounding_boxes(
                        image=frame,
                        detections=last_detections,
                        target_class=target_class,
                        shelf_info=shelf_info,
                    )
                    writer.write(annotated_frame)
                    frames_processed += 1

                current_frame_idx += 1
        finally:
            cap.release()
            writer.release()

        # Transcode with ffmpeg if available to ensure HTML5 browser compatibility (H.264/AAC with faststart MOOV atom)
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin and out_path.exists():
            temp_raw_out = out_path.with_name(f"temp_cv_{out_path.name}")
            try:
                out_path.replace(temp_raw_out)
                cmd = [
                    ffmpeg_bin,
                    "-y",
                    "-i", str(temp_raw_out),
                    "-c:v", "libx264",
                    "-preset", "fast",
                    "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart",
                    str(out_path),
                ]
                proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
                if proc.returncode == 0 and out_path.exists() and out_path.stat().st_size > 0:
                    codec_used = "h264_ffmpeg"
                    if temp_raw_out.exists():
                        temp_raw_out.unlink()
                else:
                    if temp_raw_out.exists():
                        temp_raw_out.replace(out_path)
            except Exception as e:
                logger.warning(f"ffmpeg conversion failed: {e}")
                if temp_raw_out.exists():
                    temp_raw_out.replace(out_path)

        avg_target = (sum(target_counts_history) / len(target_counts_history)) if target_counts_history else 0
        peak_target = max(target_counts_history) if target_counts_history else 0
        representative_target = int(round(np.median(target_counts_history))) if target_counts_history else 0

        return {
            "total_frames": total_frames,
            "frames_processed": frames_processed,
            "original_fps": orig_fps,
            "output_path": str(out_path),
            "codec_used": codec_used,
            "aggregated_classes": peak_class_counts,  # Peak concurrent count per class (non-inflated)
            "peak_class_counts": peak_class_counts,
            "average_target_count": round(avg_target, 1),
            "peak_target_count": peak_target,
            "representative_target_count": representative_target,
            "latest_target_count": representative_target or peak_target,
            "last_detections": last_detections,
        }

    @staticmethod
    def save_image(image: np.ndarray, output_path: Union[str, Path]) -> str:
        """Writes an OpenCV image to disk."""
        out_path = Path(output_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        success = cv2.imwrite(str(out_path), image)
        if not success:
            raise IOError(f"Failed to write image to: {out_path}")
        return str(out_path)


# Compatibility alias
ImageProcessor = OpenCVImageProcessor
