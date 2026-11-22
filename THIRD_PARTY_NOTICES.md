# Third-Party Notices and Attributions

This project, **AI-Based Retail Shelf Monitoring and Inventory Intelligence System**, is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)**.

This software incorporates, depends on, or interfaces with open-source software, datasets, and models created by third parties. We gratefully acknowledge and credit these third-party projects below in compliance with their respective licenses.

---

## Table of Contents

1. [Primary AI Engine: Ultralytics YOLOv8](#1-primary-ai-engine-ultralytics-yolov8)
2. [Datasets and Annotations](#2-datasets-and-annotations)
   - [Roboflow Universe Retail Dataset (CC BY 4.0)](#roboflow-universe-supermarket-retail-dataset)
   - [Microsoft COCO Dataset & Ultralytics COCO8](#microsoft-coco-dataset--ultralytics-coco8)
3. [Pretrained Model Weights](#3-pretrained-model-weights)
4. [Backend Dependencies (Python)](#4-backend-dependencies-python)
5. [Frontend Dependencies (Node / React)](#5-frontend-dependencies-node--react)
6. [Typography & Fonts](#6-typography--fonts)

---

## 1. Primary AI Engine: Ultralytics YOLOv8

- **Project:** [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics)
- **Copyright:** (C) 2023–2026 Ultralytics Inc.
- **License:** GNU Affero General Public License v3.0 (AGPL-3.0) / Enterprise Commercial License
- **Website:** [https://ultralytics.com](https://ultralytics.com)
- **Notice:**
  Ultralytics YOLOv8 is distributed under the GNU AGPL-3.0 copyleft license. In strict compliance with AGPL-3.0 Section 13 (Remote Network Interaction), the complete Corresponding Source code of this application is made available under AGPL-3.0. Downstream distributors, deployers, or service providers operating this system over a network must provide complete source access under AGPL-3.0 or obtain a commercial enterprise license from Ultralytics Inc.

---

## 2. Datasets and Annotations

### Roboflow Universe Supermarket Retail Dataset
- **Dataset:** Retail Object Detection Benchmark (`retail-object-detection-hqe40`)
- **Source:** [Roboflow Universe](https://universe.roboflow.com) / Idea Teknoloji & TÜBİTAK Grocery Dataset
- **License:** Creative Commons Attribution 4.0 International ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))
- **Attribution Statement:**
  Images and spatial bounding box annotations utilized in `backend/data/retail_dataset/`, `backend/data/benchmark_retail_shelf/`, and `backend/data/independent_test_50/` are derived from the Grocery Dataset published on Roboflow Universe under the CC BY 4.0 license. The original dataset classes were unified into a single class (`product_facing`) for planogram-guided shelf capacity tracking.

### Microsoft COCO Dataset & Ultralytics COCO8
- **Dataset:** Common Objects in Context (COCO)
- **Source:** [COCO Consortium](https://cocodataset.org) and [Ultralytics COCO8](https://github.com/ultralytics/ultralytics)
- **License:** Creative Commons Attribution 4.0 (Images) / GNU General Public License v3.0 (COCO8 package distribution)
- **Attribution Statement:**
  Sample images in `backend/data/benchmark_coco8/` are part of the Microsoft COCO 2017 validation split curated by Ultralytics as a lightweight diagnostic sanity suite.

---

## 3. Pretrained Model Weights

- **`backend/weights/yolov8n.pt`**: Base YOLOv8 Nano weights trained on COCO 80 classes by Ultralytics Inc. Distributed under AGPL-3.0.
- **`backend/weights/retail_product_facing_best.pt`**: Fine-tuned YOLOv8 Nano weights trained on retail product facings (3,132,707 parameters). Distributed under AGPL-3.0.

---

## 4. Backend Dependencies (Python)

| Package | License | Copyright / Source | Purpose |
| :--- | :--- | :--- | :--- |
| **FastAPI** | MIT | (C) 2018–2026 Sebastián Ramírez | High-performance asynchronous REST API framework |
| **Uvicorn** | BSD-3-Clause | (C) 2017–2026 Encode OSS Ltd | ASGI web server |
| **Pydantic / Pydantic-Settings** | MIT | (C) 2017–2026 Samuel Colvin and contributors | Data validation and configuration management |
| **SQLAlchemy** | MIT | (C) 2005–2026 Michael Bayer and contributors | Relational Database ORM and schema modeling |
| **PyTorch (`torch`)** | Modified BSD | (C) 2016–2026 Meta Platforms, Inc. & PyTorch Contributors | Deep learning tensor compute engine |
| **Torchvision** | BSD-3-Clause | (C) 2016–2026 PyTorch Contributors | Computer vision utilities and model transforms |
| **OpenCV (`opencv-python-headless`)** | Apache-2.0 | (C) 2000–2026 OpenCV Foundation | Image decoding, CLAHE illumination enhancement, video decoding |
| **NumPy** | BSD-3-Clause | (C) 2005–2026 NumPy Developers | Array manipulation and bounding-box geometry |
| **Pillow (`PIL`)** | HPND (Historical Permission Notice and Disclaimer) | (C) 2010–2026 Jeffrey A. Clark & Contributors | Image file reading and perceptual hashing |
| **Requests** | Apache-2.0 | (C) 2019 Kenneth Reitz | HTTP client library |
| **HTTPX** | BSD-3-Clause | (C) 2019–2026 Encode OSS Ltd | Asynchronous HTTP client for test suites |
| **Python-Multipart** | Apache-2.0 | (C) 2015 Andrew Dunham | Streaming multipart form file uploads |
| **Aiofiles** | Apache-2.0 | (C) 2014–2026 Tin Tvrtković | Asynchronous file I/O operations |
| **Pytest** | MIT | (C) 2004–2026 Holger Krekel and contributors | Automated unit and integration testing |

---

## 5. Frontend Dependencies (Node / React)

| Package | License | Copyright / Source | Purpose |
| :--- | :--- | :--- | :--- |
| **React** | MIT | (C) Meta Platforms, Inc. and affiliates | Declarative component UI framework |
| **React-DOM** | MIT | (C) Meta Platforms, Inc. and affiliates | DOM renderer for React |
| **Vite** | MIT | (C) 2019–2026 Yuxi (Evan) You & Vite Contributors | Modern frontend build tooling and dev server |
| **@vitejs/plugin-react** | MIT | (C) 2021–2026 Vite Contributors | React Fast Refresh Vite plugin |
| **Axios** | MIT | (C) 2014–2026 Matt Zabriskie | Promise-based HTTP client |
| **Lucide React** | ISC | (C) 2022–2026 Lucide Contributors | SVG Icon system |
| **Recharts** | MIT | (C) 2015–2026 Recharts Group | Declarative charting library for React |

---

## 6. Typography & Fonts

- **Plus Jakarta Sans**: Licensed under the [SIL Open Font License, Version 1.1](https://openfontlibrary.org/en/license/open-font-license-version-1-1). Copyright (C) 2020 The Plus Jakarta Sans Project Authors.
- **JetBrains Mono**: Licensed under the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0). Copyright (C) 2020 JetBrains s.r.o.
