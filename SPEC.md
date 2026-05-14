# AI-Based Traffic Violation Detection System

## 1. Project Overview

**Project Name:** Helmet Violation Detection System
**Type:** Computer Vision + Backend API + Frontend Dashboard
**Core Functionality:** Detect helmet/no-helmet violations from video input using custom-trained YOLOv8 model
**Target Users:** Traffic monitoring authorities, law enforcement

## 2. Technical Stack

### Backend
- Python 3.10+
- FastAPI (API framework)
- YOLOv8 (Ultralytics) for object detection
- OpenCV for video processing
- SQLite for database
- smtplib for email notifications
- python-dotenv for environment variables

### Frontend
- React.js 18
- Tailwind CSS
- Axios for API calls
- React Router for navigation

### AI/ML
- YOLOv8n as base model (pretrained)
- Custom training on helmet detection dataset
- Classes: ["helmet", "no_helmet"]

## 3. Class Index Mapping

```
0 → helmet
1 → no_helmet
```

## 4. Project Structure

```
traffic-violation-system/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── model_handler.py     # YOLOv8 model loading and inference
│   ├── video_processor.py    # Video frame extraction and processing
│   ├── database.py           # SQLite database operations
│   ├── email_service.py      # Email notification system
│   ├── config.py             # Configuration settings
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   ├── index.css
│   │   ├── components/
│   │   │   ├── Sidebar.jsx
│   │   │   ├── Navbar.jsx
│   │   │   ├── StatsCard.jsx
│   │   │   ├── ViolationCard.jsx
│   │   │   ├── UploadForm.jsx
│   │   │   └── LogsTable.jsx
│   │   └── pages/
│   │       ├── Dashboard.jsx
│   │       ├── Upload.jsx
│   │       ├── Violations.jsx
│   │       └── Logs.jsx
│   ├── package.json
│   └── vite.config.js
├── dataset/
│   ├── images/
│   │   ├── train/
│   │   └── val/
│   ├── labels/
│   │   ├── train/
│   │   └── val/
│   └── data.yaml
├── model/
│   └── best.pt               # Trained model (generated after training)
├── output/
│   └── violations/           # Saved violation images
├── .env
└── SPEC.md

## 5. API Endpoints

### POST /upload-video
- **Description:** Upload video file for processing
- **Request:** multipart/form-data with video file
- **Response:** { "status": "success", "message": "Video uploaded", "video_id": "xxx" }

### GET /violations
- **Description:** Get all violations
- **Response:** { "status": "success", "violations": [...] }

### GET /images/{id}
- **Description:** Get violation image by ID
- **Response:** Image file

### POST /send-email
- **Description:** Send violation report via email
- **Request:** { "violation_id": 1, "email": "user@example.com" }
- **Response:** { "status": "success", "message": "Email sent" }

### GET /stats
- **Description:** Get dashboard statistics
- **Response:** { "total_violations": N, "helmet_detections": N, "no_helmet_detections": N }

## 6. Database Schema

### Table: violations
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key, auto-increment |
| type | TEXT | Violation type ("helmet" or "no_helmet") |
| timestamp | DATETIME | When violation occurred |
| image_path | TEXT | Path to saved image |
| plate | TEXT | Detected number plate (optional) |
| confidence | FLOAT | Detection confidence score |

## 7. Detection Pipeline

1. **Video Input** → cv2.VideoCapture() reads video file
2. **Frame Extraction** → Extract frames sequentially (every 5th frame for performance)
3. **Resize** → Resize frames to 640x640 for model input
4. **Detection** → YOLOv8 model inference on each frame
5. **Confidence Filter** → Ignore detections below 0.5 threshold
6. **Violation Logic** → If class_id == 1 (no_helmet), mark as violation
7. **Save Evidence** → Save frame with bounding box, label, timestamp
8. **Store Record** → Insert violation record into SQLite database
9. **Duplicate Control** → Save violation image once every 3 seconds max

## 8. UI Design

### Layout
- **Sidebar:** Fixed left sidebar with navigation links
- **Top Navbar:** App title and user info
- **Main Content:** Dynamic content area

### Pages
1. **Dashboard (/)** - Statistics cards, recent violations
2. **Upload (/upload)** - Video upload form with drag-drop
3. **Violations (/violations)** - Gallery view of violation images
4. **Logs (/logs)** - Table view of all violation records

### Color Scheme
- Primary: Blue (#3B82F6)
- Danger/Violation: Red (#EF4444)
- Success: Green (#10B981)
- Background: Gray (#F3F4F6)
- Card Background: White (#FFFFFF)

## 9. Email System

- SendGrid Web API configuration via environment variables
- Email template with violation details
- Image attachment support
- Subject: "Traffic Violation Detected - [TIMESTAMP]"

## 10. Model Training Specification

### Dataset
- Helmet detection dataset (Kaggle format with YOLO annotations)
- Minimum 500 images for training
- Classes: helmet, no_helmet

### Training Configuration
- Base model: yolov8n.pt (pretrained)
- Epochs: 50
- Image size: 640x640
- Batch size: 16

### Validation Metrics
- Precision
- Recall
- mAP@0.5

## 11. Performance Optimizations

- Frame skipping (process every 5th frame)
- Resize frames to 640x640 before detection
- GPU acceleration when available (CUDA)
- Batch processing where applicable

## 12. Error Handling

- Video load failure: Return 400 error with message
- Empty frames: Skip and continue
- Model loading error: Return 503 with retry suggestion
- Database errors: Log and return 500

## 13. Duplicate Control

- Track last saved violation timestamp
- Minimum 3-second interval between saves
- Unique filename: violation_{timestamp}.jpg
