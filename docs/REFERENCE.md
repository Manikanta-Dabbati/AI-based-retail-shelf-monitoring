# AI-Based Retail Shelf Monitoring and Inventory Intelligence System

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch 2.x](https://img.shields.io/badge/PyTorch-2.x-EE4C2C.svg?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18.2+-61DAFB.svg?logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-5.2+-646CFF.svg?logo=vite&logoColor=white)](https://vitejs.dev/)
[![Backend Tests](https://img.shields.io/badge/Backend%20Pytest-74%20Passed%20%7C%201%20Skipped-success.svg)](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/backend/tests/)
[![Frontend Tests](https://img.shields.io/badge/Frontend%20Tests-9%20Passed-success.svg)](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/frontend/tests/)
[![Status](https://img.shields.io/badge/Core%20Idea-End--to--End%20Verified-brightgreen.svg)](#feature-status)

An enterprise-grade computer vision and inventory intelligence platform designed for automated retail shelf monitoring, planogram compliance tracking, real-time out-of-stock (OOS) detection, and automated restocking dispatch.

Powered by a **Fine-Tuned YOLOv8n Retail Product Detector**, **Ultralytics YOLOv8**, **OpenCV**, **PyTorch**, **FastAPI**, **SQLAlchemy (SQLite/PostgreSQL)**, and **React.js + Vite + Recharts**.

---

## Visual Tour & System Screenshots

| View | Screenshot | Description |
| :--- | :--- | :--- |
| **Real-Time Executive Dashboard** | ![Executive Dashboard](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/release_evidence/smoke_test/smoke_1_dashboard.png) | High-level store health metrics, capacity fill rates, stock distribution donut chart, and real-time planogram bay telemetry. |
| **Custom Retail Detection Studio** | ![Retail Detection](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/release_evidence/smoke_test/smoke_3_retail_image_detection.png) | Fine-tuned YOLOv8n single-class product detector identifying packaged retail goods with 24 crisp bounding boxes and occupancy tracking. |
| **Inventory Presentation & Decoupling** | ![Inventory Management](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/release_evidence/smoke_test/smoke_2_inventory.png) | Strict separation between camera visual observations and trusted physical stock ledgers, preventing camera noise from altering ERP balances. |
| **Video Sweep & Peak Non-Overcounting** | ![Video Detection](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/release_evidence/smoke_test/smoke_4_video_detection_decoupling.png) | Mobile video sweep processing extracting keyframes with non-overcounting peak algorithms and HTML5 video playback. |
| **COCO Baseline Domain Comparison** | ![COCO Baseline Failure](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/release_evidence/smoke_test/smoke_5_coco_foreign_filtering.png) | Diagnostic proof demonstrating why standard COCO detectors fail on packaged grocery goods, showing explicit foreign target rejection. |
| **Alerts Lifecycle Control Room** | ![Stock Alerts](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/release_evidence/smoke_test/smoke_6_alerts.png) | Real-time stockout notifications, discrepancy warnings, and independent two-phase acknowledge/resolve workflows. |
| **Immutable Detection History** | ![Detection History](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/release_evidence/smoke_test/smoke_7_history.png) | Comprehensive audit trail logging media type, execution latencies, detected object counts, and model configurations. |

---

## 1. Project Overview

The **AI-Based Retail Shelf Monitoring and Inventory Intelligence System** bridges physical retail store shelf operations with real-time digital inventory intelligence. Using overhead and aisle-facing cameras or associate mobile video sweeps, the system continuously analyzes product facings, calculates visual shelf capacity utilization, identifies misplaced items, and automatically alerts store staff before stockouts disrupt customer purchasing.

```
       +--------------------+       +--------------------+
       | Fixed Shelf Camera |       | Mobile Video Sweep |
       +---------+----------+       +---------+----------+
                 |                            |
                 +-------------+--------------+
                               | (HTTP Multipart Upload)
                               v
               +-------------------------------+
               |   FastAPI Application Gateway  |
               +---------------+---------------+
                               |
            +------------------+------------------+
            |                                     |
            v                                     v
+-----------------------+             +-----------------------+
|  OpenCV Preprocessing |             |  Planogram & Business |
| (CLAHE Normalization) |             |  Telemetry Engine     |
+-----------+-----------+             +-----------+-----------+
            |                                     |
            v                                     |
+-----------------------+                         |
| YOLOv8n Retail Engine |                         |
| (Single-Class Facing) |                         |
+-----------+-----------+                         |
            |                                     |
            +------------------+------------------+
                               |
                               v
               +-------------------------------+
               |  Inventory Decision Automata  |
               |  (2-Scan Confirmation & Anomaly|
               |   Protection Safeguards)      |
               +---------------+---------------+
                               |
             +-----------------+-----------------+
             |                                   |
             v                                   v
+-----------------------+             +-----------------------+
| SQLAlchemy Persistence|             | React + Vite Operator |
| (Isolated Audit Trail)|             | Real-Time Dashboard   |
+-----------------------+             +-----------------------+
```

---

## Feature Status

| Capability | Status | Notes |
|---|---|---|
| Fine-tuned YOLOv8n Retail Detection + COCO Fallback | Implemented | `retail_product_facing_best.pt` + `yolov8n.pt`, CLAHE enhancement |
| Video Keyframe Sweep (Non-Overcounting) | Implemented | Peak/median aggregation, H.264 playback |
| Decoupled Visual Telemetry vs. Physical Stock Ledger (`INV-01`–`INV-04`) | Implemented | 2-scan zero confirmation, ghost-stock & mixed-SKU flags, associate audit API |
| Duplicate Scan Deduplication (`SEC-05`) | Implemented | Unconditional SHA-256 hash comparison (`media_hash == last_image_hash`) |
| Alerts Lifecycle & Detection History | Implemented | Deduplication, acknowledge/resolve, immutable audit trail |
| React 18 + Vite + Recharts Dashboard (Desktop + LAN) | Implemented | Dual themes, 10 shelves, empty-space detection, proxies API cleanly via Vite `--host 0.0.0.0` |
| Camera Tamper / Low-Luminance Guard (`SEC-06`) | Planned | Documented design target; not yet implemented in `backend/app/` |
| Time-Windowed Deduplication (60s window) | Planned | Current check suppresses consecutive identical hashes without TTL |
| Auth / RBAC, Docker & CI/CD | Planned | Local single-store demo profile today (CORS includes `*`) |

---

## 2. Real Retail Problem Being Solved

In supermarket operations, stockouts cause an estimated \$1 trillion in lost retail sales globally each year:
1. **The "Phantom Inventory" Blind Spot:** Enterprise Resource Planning (ERP) systems record physical warehouse and store inventory balances based on purchase orders and point-of-sale (POS) scans. However, POS cannot see whether products physically sit on shelf facings where customers can reach them, or are trapped in backroom pallets, misplaced in the wrong aisle, or stolen.
2. **Failure of Pretrained Object Detectors:** General-purpose computer vision detectors (such as models trained on COCO 80 classes) detect everyday objects like `person`, `car`, or generic `bottle`, but **completely fail to locate dense, varied retail merchandise boxes, tins, pouches, and cartons** (yielding 0.00% recall on retail packaged goods).
3. **Fragility of Naive Vision Systems:** Naive computer vision systems create operational chaos by immediately zeroing inventory balances when an associate walks past a camera or temporary shadows fall on a shelf.

This system directly solves these challenges with specialized fine-tuned retail detectors, formal separation between visual shelf facings and physical ERP stock, and two-scan confirmation state machines.

---

## 3. Architecture & System Flow

The platform is organized as a modular, decoupled microservice architecture:
- **Backend API (`backend/app`):** Built with FastAPI, Pydantic v2 validation, and SQLAlchemy ORM.
- **Computer Vision Service (`backend/app/services/detection.py`):** Encapsulates Ultralytics YOLOv8 with thread-safe multi-model caching (`retail_product_facing_best.pt` primary, `yolov8n.pt` COCO fallback).
- **Image Processing (`backend/app/services/image_processing.py`):** OpenCV-based CLAHE lighting enhancement, bounding box annotation, and video frame extraction with representative non-overcounting peak algorithms.
- **Inventory Intelligence (`backend/app/services/inventory_service.py`):** Planogram mapping, facing-to-stock heuristics, duplicate image deduplication, and anomaly drop filters.
- **Alert Lifecycle (`backend/app/services/alert_service.py`):** Decoupled two-phase acknowledgement and resolution workflow.
- **Frontend Dashboard (`frontend/src`):** React 18 SPA bundled with Vite, styled with custom CSS dark-mode glassmorphism, Recharts visualization, and Lucide icons.

```
retail-shelf-monitoring/
│
├── backend/
│   ├── app/
│   │   ├── main.py                   # FastAPI application factory, CORS, exception handlers
│   │   ├── config.py                 # Pydantic Settings & environment variables
│   │   ├── database.py               # SQLAlchemy database session & schema migrator
│   │   ├── models/                   # Relational ORM models
│   │   │   ├── product.py            # 'products' catalog table
│   │   │   ├── inventory.py          # 'inventory' table (stock, facings, confidence)
│   │   │   ├── detection_history.py  # 'detection_history' immutable audit trail
│   │   │   ├── alert.py              # 'stock_alerts' table
│   │   │   └── shelf.py              # 'shelves' table (planogram mapping)
│   │   ├── schemas/                  # Pydantic Request & Response validation schemas
│   │   ├── routers/                  # Modular APIRouters (products, inventory, detect, alerts, history)
│   │   ├── services/                 # Business logic and AI services
│   │   └── utils/helpers.py          # Seed data and cryptographic hash helpers
│   ├── data/
│   │   ├── benchmark_retail_shelf/   # Locked 10-image benchmark dataset (335 items)
│   │   ├── independent_test_50/      # 50-image independent evaluation dataset (1,775 items)
│   │   ├── demo_retail_inventory.db  # Pristine demonstration database
│   │   └── runs/train_retail/        # Training plots, metrics curves & weights
│   ├── weights/
│   │   ├── retail_product_facing_best.pt # Fine-tuned YOLOv8n Retail Detector (3.13M parameters)
│   │   └── yolov8n.pt                # Base pretrained COCO weights
│   ├── tests/                        # Automated Pytest Suite (74 passed, 1 skipped)
│   │   ├── conftest.py               # Isolated ephemeral test DB harness
│   │   ├── test_inventory_integrity_gate.py # Authoritative physical-stock boundary tests
│   │   ├── test_retail_intelligence_scenarios.py # Edge-case retail scenario regressions
│   │   ├── test_evaluation_metrics.py# Mathematical unit tests for mAP & matching
│   │   ├── test_all_endpoints.py     # End-to-end CRUD and detection API tests
│   │   └── test_audit_enhancements.py# Upload bounding, COCO rejection, migration tests
│   ├── scripts/                      # Accuracy evaluation & benchmark utilities
│   ├── requirements.txt              # Backend Python dependencies
│   └── .env.example                  # Backend environment template
├── frontend/
│   ├── src/
│   │   ├── components/               # UI Views (Dashboard, Detection, Inventory, Alerts, History)
│   │   ├── services/api.js           # Axios API client
│   │   ├── App.jsx                   # Master dashboard container
│   │   └── main.jsx                  # React DOM entrypoint
│   ├── tests/                        # Node test suite (9 Tests)
│   │   ├── api_contract.test.js      # Contract tests
│   │   └── inventory_presentation.test.js # Inventory presentation decoupling tests
│   ├── package.json                  # Frontend dependencies
│   └── vite.config.js                # Vite build and proxy configuration
├── release_evidence/                 # Smoke tests and visual release evidence
├── LICENSE                           # GNU Affero General Public License v3.0 (AGPL-3.0)
├── THIRD_PARTY_NOTICES.md            # Attributions for Ultralytics, Roboflow, PyTorch, React, etc.
├── .env.example                      # Root environment template
└── README.md                         # Project documentation
```

---

## 4. AI/ML Model Explanation & Single-Class Architecture

### Pretrained COCO Baseline (`yolov8n.pt`)
Standard YOLOv8n is pretrained on Microsoft COCO (Common Objects in Context), comprising 80 general object categories. Only a handful of these categories (`bottle`, `cup`, `banana`, `apple`, `orange`) overlap with supermarket goods, while packaging formats such as `box`, `can`, `pouch`, and `carton` are completely absent. On packaged retail shelves, the COCO baseline scores **0.00% to 0.85% recall**, failing to localize customer merchandise.

### Fine-Tuned Custom Retail Model (`retail_product_facing_best.pt`)
- **Base Architecture:** YOLOv8 Nano (73 layers, 3,132,707 parameters, 8.6 GFLOPs).
- **Target Single Class:** `product_facing` (class 0).
- **Training Strategy:** Transfer learning with frozen backbone feature extraction, unfreezing the C2f feature pyramid network (FPN) and detection heads.
- **Single-Class Advantage:** Retail shelves present thousands of distinct brand logos on identical packaging geometry. Rather than diluting gradient updates across thousands of rare SKU classes, the model specializes exclusively in generic product package localization. **Individual SKU binding is derived deterministically from the shelf bay's registered planogram mapping.**

---

## 5. Model Training Performance & Curves

The custom retail detector was fine-tuned over the supermarket grocery dataset with early stopping on validation mAP@50:

| Metric Curves | Confusion Matrix |
| :---: | :---: |
| ![Training Results](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/backend/data/runs/train_retail/results.png) | ![Confusion Matrix](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/backend/data/runs/train_retail/confusion_matrix.png) |
| **Precision-Recall Curve (mAP@0.50 = 93.7%)** | **F1-Confidence Curve (Optimal Conf = 0.48)** |
| ![PR Curve](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/backend/data/runs/train_retail/BoxPR_curve.png) | ![F1 Curve](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/backend/data/runs/train_retail/BoxF1_curve.png) |

---

## 6. Dataset Provenance, Scope & License Obligations

All research and evaluation datasets adhere strictly to open-source licenses:

1. **Source Benchmark:** Roboflow Universe Supermarket Retail Object Detection benchmark, derived from the peer-reviewed Idea Teknoloji / TÜBİTAK Grocery Dataset.
2. **License:** Creative Commons Attribution 4.0 International ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) — fully permissive for evaluation, benchmarking, academic research, and commercial prototyping with attribution.
3. **Partitioning:**
   - **Training split:** 50 images, 1,600 product facing instances.
   - **Validation split:** 15 images, 568 product facing instances.
   - **Locked Benchmark (`BENCHMARK-10-ORIGINAL`):** 10 images, 335 product facing instances.
   - **Independent Generalization Set (`BENCHMARK-50-INDEPENDENT`):** 50 images, 1,775 product facing instances across 4 distinct camera profiles and 11 planograms.
4. **Leakage & Duplicate Audit:**
   - Verified with [`backend/scripts/audit_independent_dataset.py`](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/backend/scripts/audit_independent_dataset.py).
   - Exact SHA-256 Collisions: **0** across all splits.
   - Perceptual Average Hash Matches (Hamming distance $\le 5$): **0**.

---

## 7. Benchmark Methodology & Identity Reconciliation

To prevent confusion between distinct evaluation datasets, the benchmarks have stable canonical identities:

| Benchmark Identifier | Physical Path | Images | Ground-Truth Objects | Cameras | Planograms | Purpose |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **`BENCHMARK-10-ORIGINAL`** | `backend/data/benchmark_retail_shelf/` | 10 | 335 | C1 (iPhone 5S) | P01–P06 | Locked held-out baseline comparison |
| **`BENCHMARK-50-INDEPENDENT`**| `backend/data/independent_test_50/images` | 50 | 1,775 | C1, C2, C3, C4 | P01–P10, P12 | Independent cross-camera generalization |

---

## 8. Verified AI Accuracy Metrics

### Locked 10-Image Benchmark (`BENCHMARK-10-ORIGINAL`, 335 Instances)

| Metric | Pretrained YOLOv8n (COCO80 Baseline) | Custom Retail Detector (`conf=0.35, iou=0.50`) | Custom Retail Calibrated (`conf=0.50, iou=0.45`) |
| :--- | :---: | :---: | :---: |
| **True Positives (TP)** | 0 / 335 items | 298 / 335 items | **304 / 335 items** |
| **False Positives (FP)** | 7 | 115 | **92 (-20.0%)** |
| **False Negatives (FN)** | 335 | 37 | **31** |
| **Localization Precision** | 0.00% | 72.15% | **76.77% (+4.62%)** |
| **Localization Recall** | 0.00% | 88.96% | **90.75% (+1.79%)** |
| **F1-Score** | 0.00% | 79.68% | **83.17% (+3.49%)** |
| **mAP@0.50** | 0.99% | 81.43% | **81.43%** |
| **mAP@0.50:0.95** | — | 51.94% | **51.94%** |
| **Counting MAE** | 33.50 units | 7.80 units | **6.10 units (-21.8% error)** |

#### Canonical 10-Image Manifest Breakdown (`conf=0.35, iou=0.50`)

| Image Filename | Ground Truth (GT) | Detections | Error ($\|GT - Pred\|$) | TP | FP | FN |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `C1_P01_N1_S3_2_JPG.rf.2a4b6986fbf8a837c9fe2b639f688648.jpg` | 15 | 24 | 9 | 15 | 9 | 0 |
| `C1_P01_N2_S2_1_JPG.rf.75fabab5ef6cf89e96239f9b485cf7ae.jpg` | 10 | 23 | 13 | 10 | 13 | 0 |
| `C1_P01_N2_S3_1_JPG.rf.baa15acde818a3eb563fa854b1cb0c33.jpg` | 15 | 21 | 6 | 15 | 6 | 0 |
| `C1_P02_N4_S2_1_JPG.rf.bde873c78e08eab384d6ad9d9f07027f.jpg` | 18 | 31 | 13 | 18 | 13 | 0 |
| `C1_P03_N1_S2_2_JPG.rf.b58aa4bf7795cbdd723997397d69e419.jpg` | 30 | 31 | 1 | 30 | 1 | 0 |
| `C1_P03_N1_S3_1_JPG.rf.0af8994324c95f72a699e70ec2efe719.jpg` | 45 | 48 | 3 | 12 | 36 | 33 |
| `C1_P03_N2_S2_1_JPG.rf.db798f003ca3fe912370c3dbf54c199d.jpg` | 28 | 28 | 0 | 28 | 0 | 0 |
| `C1_P03_N3_S2_1_JPG.rf.5df0df92c7018ab1423ff180c547db44.jpg` | 30 | 43 | 13 | 29 | 14 | 1 |
| `C1_P04_N1_S5_2_JPG.rf.26630e4a2d2e8d7a84a4f6c4018fe343.jpg` | 82 | 95 | 13 | 80 | 15 | 2 |
| `C1_P06_N1_S5_1_JPG.rf.222fdf20a72f045e8e63d1877d759980.jpg` | 62 | 69 | 7 | 61 | 8 | 1 |
| **TOTALS / BENCHMARK SUMMARY** | **335** | **413** | **78 (MAE: 7.80)** | **298** | **115** | **37** |

> **Accounting Invariant & Arithmetic Precision:**
> - Across 9 of the 10 images (excluding `C1_P03_N1_S3_1`), GT is 290 items, TP is 286 items (**98.62% recall**), count error is 75, and 9-image MAE is **8.33 units**.
> - Overall 10-image benchmark MAE is $78 / 10 = \mathbf{7.80\text{ units}}$.
> - A single image (`C1_P03_N1_S3_1`) accounts for 33 of the 37 false negatives (89.2% of all misses) due to severe downward shelf rail perspective where bounding box IoUs fell in the 0.35–0.48 range.

---

### Independent 50-Image Benchmark (`BENCHMARK-50-INDEPENDENT`, 1,775 Instances)

| Evaluation Metric | COCO Pretrained Baseline (`conf=0.35`) | Custom Retail Detector (`conf=0.35, iou=0.50`) | Custom Retail Calibrated (`conf=0.50, iou=0.45`) | Ultralytics `model.val()` Continuous Sweep |
| :--- | :---: | :---: | :---: | :---: |
| **True Positives (TP)** | 15 / 1,775 | 1,704 / 1,775 | **1,701 / 1,775** | 1,662 (@ max F1) |
| **False Positives (FP)** | 8 | 277 | **196 (-29.2% FP reduction)** | 110 (@ max F1) |
| **False Negatives (FN)** | 1,760 | 71 | **74** | 113 (@ max F1) |
| **Localization Precision** | 65.22% | 86.02% | **89.67% (+3.65%)** | **93.80%** |
| **Localization Recall** | 0.85% | **96.00%** | 95.83% | 93.63% |
| **F1-Score** | 1.67% | 90.73% | **92.65% (+1.92%)** | **93.71%** |
| **mAP@0.50** | 0.99% (val: 1.06%) | 94.56% | 93.69% | **95.33%** |
| **mAP@0.50:0.95** | 0.54% (val: 0.18%) | 59.31% | 59.17% | **59.72%** |
| **Counting MAE** | 35.04 units | 5.76 units | **4.44 units (-22.9% error)**| — |
| **Empty Shelf Negative Control**| 0 Preds (0 FP) | 0 Preds (0 FP) | **0 Preds (0 FP)** | 0 Preds |

---

## 9. Hardware Performance & Latency Breakdown

Benchmarked empirically on an Intel Core i5 CPU runtime:
- **Processor:** 13th Gen Intel(R) Core(TM) i5-1334U (10 Physical Cores, 12 Logical Cores)
- **System Memory:** 16 GB RAM
- **Acceleration:** None (CPU Execution, CUDA Available: False)
- **Python Runtime:** Python 3.13, PyTorch 2.15, Ultralytics 8.4

### Stage-by-Stage Latency Profiling (15 Repetitions)

| Processing Stage | Mean Latency | Throughput / FPS | Notes |
| :--- | :---: | :---: | :--- |
| **Stage 1: Cold-Start Model Load** | 44.00 ms | — | Weights loaded into CPU RAM from disk |
| **Stage 2: Image Decoding & Preprocessing**| 3.44 ms | ~290 FPS | `cv2.imdecode` + letterbox resize to 640x640 |
| **Stage 3: Neural Inference (YOLOv8n CPU)**| 56.12 ms | ~17.8 FPS | FP32 forward pass on 10-core Intel i5-1334U |
| **Stage 4: Postprocessing (NMS + Rescaling)**| 1.19 ms | ~840 FPS | Non-Maximum Suppression at IoU=0.45 |
| **Detector Subtotal (Stages 2 + 3 + 4)** | **62.95 ms** | **~15.9 FPS** | Total computer vision engine latency |
| **Stage 5: Database Write & Commit** | 7.06 ms | — | Transactional write of audit record & telemetry |
| **Stage 6: Full HTTP End-to-End Latency** | 226.92 ms | ~4.4 req/s | Multipart image payload transfer, JSON serialization |
| **Stage 7: Sequential Video Processing** | 70.75 ms/frame | **14.14 FPS** | Sequential frame decoding, inference, and tracking |

---

## 10. Inventory Safeguards & Business Logic Automata

To prevent naive vision errors, camera noise, or model misclassifications from corrupting retail operations, the platform enforces strict separation between visual camera observations and trusted physical inventory balances.

### Four Distinct Inventory Metrics & Data Boundary

```mermaid
stateDiagram-v2
    [*] --> Stocked: Shelf Detection (count > 0)
    Stocked --> SuspectedStockout: First Zero Scan (Drop Anomaly)
    SuspectedStockout --> Stocked: Restocked Scan (count > 0)
    SuspectedStockout --> SuspectedStockout: Duplicate Image (SHA-256 match)
    SuspectedStockout --> ConfirmedStockout: Second Distinct Zero Scan
    ConfirmedStockout --> Stocked: Vision Restocked Scan (Auto-Resolve)
    ConfirmedStockout --> VerifiedZero: Associate Physical Audit (count = 0)
```

| Metric | Field Name | Authoritative Source | Mutated by Camera Scans? | Purpose & Role |
| :--- | :--- | :--- | :---: | :--- |
| **1. Physical Stock** | `current_stock` | Associate In-Store Audit (`POST /inventory/{id}/audit`), POS checkout, or ERP manifest | **NO (0% Mutation)** | Trusted physical ledger balance. Represents verified on-hand inventory including backstock depth. |
| **2. Visible Facings** | `visible_facings` | Real-time YOLOv8 detection on current image or video stream | **YES** (Visual Telemetry Only) | Instantaneous front-facing product count. Calculates facing fill rate (`visible_facings / facing_capacity`). |
| **3. Estimated Stock** | `estimated_minimum_stock`| Derived lower bound ($\max(\text{visible\_facings}, \text{current\_stock})$ or camera count) | **YES** (Derived Telemetry) | Observational lower bound estimating total visible items. Never written to `current_stock`. |
| **4. Discrepancy Indicators** | `confidence_status`, `verification_needed` | Comparison logic between physical stock and camera observations | **YES** (Alerting Flags) | Actionable flags requiring associate investigation (`INVENTORY_DISCREPANCY`, `MIXED_SKU_OBSERVATION_VERIFICATION_NEEDED`). |

### Core Business Logic Safeguards

1. **Authoritative Physical Stock Boundary (`INV-01`):**  
   Camera detections strictly update visual telemetry (`visible_facings`, `last_scan_count`, `facing_status`, `confidence_status`). **Under no circumstances does camera detection automatically increment or overwrite `current_stock`**.
2. **Ghost Stock & Inventory Discrepancy Flagging (`INV-02`):**  
   If the physical inventory ledger shows 0 units (`current_stock = 0`, out-of-stock) but the shelf camera detects $\ge 1$ items, the system does **not** assume the shelf has been restocked. Instead, it raises an actionable `INVENTORY_DISCREPANCY` alert with `verification_needed = True`.
3. **Mixed-SKU Bay Planogram Uncertainty (`INV-03`):**  
   When multiple product SKUs are assigned to the same bay without planogram coordinate partitions, the system updates aggregate visual telemetry and flags `MIXED_SKU_OBSERVATION_VERIFICATION_NEEDED`.
4. **Two-Scan Stockout Confirmation State Machine (`INV-04`):**  
   A single scan detecting 0 facings on a previously stocked shelf is classified as `UNCONFIRMED_ZERO` (`SUSPECTED_STOCKOUT`). Trusted stock is preserved. Only when a **second consecutive, distinct scan** confirms 0 facings does the system transition to `CONFIRMED_FACINGS_EMPTY` and escalate an alert.
5. **Duplicate Scan Deduplication (`SEC-05`):**  
   Every uploaded frame is fingerprinted via SHA-256 (`media_hash`). If an identical image matches the previous scan (`inv.last_image_hash`), the system logs the observation without advancing stockout confirmation counters. *(A 60-second TTL window is planned.)*
6. **Camera Tamper & Illumination Safety (`SEC-06` — Planned):**  
   Low-luminance frame rejection (mean pixel brightness $< 15$) is planned for a future release and is not yet enforced in `backend/app/`.

---

## 11. RESTful API Endpoints

### Computer Vision Detection
- `POST /detect/image`: Process shelf photograph (max 25MB). Applies CLAHE, YOLO inference, planogram inventory telemetry updates, and alert generation.
- `POST /detect/video`: Process shelf video stream (max 100MB). Keyframe sampling with non-overcounting peak algorithms.
- `GET /detect/results`: Query paginated detection history with model configuration metadata.

### Catalog Management
- `GET /products`: List all registered merchandise.
- `POST /products`: Register product SKU (validates against supported detection classes).
- `GET /products/{id}`: Retrieve product details.
- `PUT /products/{id}`: Update product metadata.
- `DELETE /products/{id}`: Delete product.

### Inventory & Planogram
- `GET /inventory`: Query all shelf bays with facing counts, stock levels, and confidence status.
- `GET /inventory/summary`: Storewide KPI summary (total products, low-stock bays, out-of-stock bays, occupancy).
- `POST /inventory/{id}/audit`: Submit associate physical cycle count reconciliation.

### Stock Alerts
- `GET /alerts`: Query active and historical alerts.
- `POST /alerts/{id}/acknowledge`: Mark an alert as acknowledged by staff.
- `POST /alerts/{id}/resolve`: Mark an alert as resolved.
- `POST /alerts/acknowledge-all` / `POST /alerts/resolve-all`: Bulk alert actions.

---

## 12. Quickstart & Installation

### Prerequisites
- **Python:** 3.10 or higher
- **Node.js:** 18.0 or higher
- **Git**

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring.git
cd AI-based-retail-shelf-monitoring

# 2. Setup Python virtual environment & backend dependencies
python -m venv backend/venv

# Windows (PowerShell):
backend\venv\Scripts\Activate.ps1
# Linux / macOS (Bash):
# source backend/venv/bin/activate

pip install --upgrade pip
pip install -r backend/requirements.txt

# 3. Setup Frontend dependencies
cd frontend
npm install
cd ..
```

---

## 13. Running the System

You can run the platform in two terminals:

### Terminal 1: Backend API Server

```bash
# Initialize pristine demo database (optional, pre-seeded)
python backend/scripts/create_demo_db.py

# Launch FastAPI backend (add --demo to use the synthetic demo database)
python backend/run.py --demo
```
- API Server: `http://127.0.0.1:8000`
- Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`
- Health Status: `http://127.0.0.1:8000/health`

### Terminal 2: React Frontend (Desktop + Local Network)

```bash
cd frontend
# Desktop only:
npm run dev
# Desktop + phones/tablets on same LAN (API calls route through Vite proxy):
npx vite --host 0.0.0.0 --port 5173
```
- Web Application: `http://localhost:5173` (or `http://<your-PC-LAN-IP>:5173` on mobile)

---

## 14. Verification & Testing

### Backend Automated Test Suite (74 passed, 1 skipped)
```bash
pytest -v backend/tests
```
Runs the pytest unit, integration, and scenario suite against an isolated ephemeral SQLite database (`conftest.py`).

### Frontend Test Suite (9 Tests) & Production Build
```bash
cd frontend
npm test
npm run build
cd ..
```

### Reproduce Accuracy Benchmarks
```bash
# 10-Image Locked Benchmark
python backend/scripts/evaluate_shelf_accuracy.py --data-dir backend/data/benchmark_retail_shelf --weights backend/weights/retail_product_facing_best.pt --conf 0.50 --iou 0.45

# 50-Image Independent Cross-Camera Benchmark
python backend/scripts/evaluate_shelf_accuracy.py --data-dir backend/data/independent_test_50/images --weights backend/weights/retail_product_facing_best.pt --conf 0.50 --iou 0.45 --no-clahe-compare

# Dataset Zero-Leakage Audit
python backend/scripts/audit_independent_dataset.py
```

---

## 15. Contributing

Contributions to improve retail shelf monitoring, add camera adaptors, or optimize inference are welcome!

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/retail-enhancement`).
3. Ensure all backend tests pass (`pytest backend/tests`) and frontend tests pass (`npm test`).
4. Commit your changes (`git commit -m 'feat: add retail enhancement'`).
5. Push to the branch (`git push origin feature/retail-enhancement`).
6. Open a Pull Request.

---

## 16. License & Third-Party Attributions

This project is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)** — see the [LICENSE](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/LICENSE) file for complete details.

### Third-Party Notices
- **Ultralytics YOLOv8:** (C) Ultralytics Inc., licensed under AGPL-3.0.
- **Grocery Dataset:** Curated via Roboflow Universe, licensed under Creative Commons Attribution 4.0 ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
- **COCO Dataset:** Microsoft COCO Consortium, licensed under CC BY 4.0.
- Comprehensive notices for PyTorch, OpenCV, FastAPI, React, and Lucide are provided in [THIRD_PARTY_NOTICES.md](https://github.com/Manikanta-Dabbati/AI-based-retail-shelf-monitoring/blob/main/THIRD_PARTY_NOTICES.md).
