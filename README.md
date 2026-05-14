# Traffic Violation Detection System

Helmet violation detection app built with YOLOv8, FastAPI, and React.

## What it does
- Detects `helmet` and `no_helmet` in images and videos
- Saves annotated evidence and violation records
- Extracts plate text with OCR
- Generates exportable reports
- Sends violation reports by email
- Supports login with viewer, reviewer, and admin roles

## Project layout
```text
traffic-violation-system/
  backend/      FastAPI app, database, OCR, reporting
  frontend/     React dashboard
  dataset/      YOLO training data
  model/        Trained weights
  output/       Saved evidence images
  uploads/      Uploaded media
```

## Run locally

### Backend
```powershell
cd C:\Users\mayan\traffic-violation-system\backend
pip install -r requirements.txt
python main.py
```

### Frontend
```powershell
cd C:\Users\mayan\traffic-violation-system\frontend
npm install
npm run dev
```

## Environment
Create `C:\Users\mayan\traffic-violation-system\.env`:
```env
EMAIL_PROVIDER=sendgrid
SENDGRID_API_KEY=your_sendgrid_api_key
SENDGRID_FROM_EMAIL=your_verified_sender@example.com
SENDGRID_FROM_NAME=Traffic Violation System

DATABASE_URL=violations.db
API_HOST=0.0.0.0
API_PORT=8000
MODEL_PATH=model/helmet_detection/weights/best.pt
VIOLATION_CONFIDENCE_THRESHOLD=0.35
HELMET_CONFIDENCE_THRESHOLD=0.5
FRAME_SKIP=5
SAVE_INTERVAL=3
ALLOWED_EXTENSIONS=mp4,avi,mov,mkv
```

## Training
If you want to retrain the helmet model:
```powershell
cd C:\Users\mayan\traffic-violation-system
python train_model.py
```

Dataset must be in YOLO format:
```text
dataset/
  images/train
  images/val
  labels/train
  labels/val
  data.yaml
```

## Main API endpoints
- `GET /health`
- `GET /stats`
- `POST /upload-image`
- `POST /upload-video`
- `GET /violations`
- `GET /violations/{id}`
- `GET /images/{id}`
- `GET /reports/{id}`
- `POST /send-email`
- `DELETE /violations/{id}`

## Notes
- The app currently focuses on bike helmet violations only.
- Change the default admin password before sharing the project.
- Keep `.env`, `violations.db`, `uploads/`, and `output/` out of Git.
