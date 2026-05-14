"""FastAPI application for Traffic Violation Detection System."""
import os
import sys
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional
import uuid

from fastapi import FastAPI, File, UploadFile, HTTPException, Query, BackgroundTasks, Depends, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from pydantic import BaseModel

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).parent))

from config import ALLOWED_EXTENSIONS, BASE_DIR, OUTPUT_DIR, DEFAULT_DETECTION_MODE
from database import db, Database
from model_handler import get_model_handler
from video_processor import get_processor
from email_service import get_email_service
from auth import create_token, get_current_user, require_roles
from law_rules import get_violation_law
from ocr_service import detect_plate_text
from report_service import build_report_html

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="Traffic Violation Detection API",
    description="AI-based helmet violation detection system",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request models
class EmailRequest(BaseModel):
    violation_id: int
    email: str


class LoginRequest(BaseModel):
    username: str
    password: str


class UserCreateRequest(BaseModel):
    username: str
    password: str
    role: str


class ReviewRequest(BaseModel):
    status: str
    notes: Optional[str] = None


class ViolationResponse(BaseModel):
    id: int
    type: str
    timestamp: str
    image_path: Optional[str]
    plate: Optional[str]
    confidence: Optional[float]


# Response models
class StatsResponse(BaseModel):
    total_violations: int
    helmet_detections: int
    no_helmet_detections: int
    total_fines: int = 0
    approved: int = 0
    rejected: int = 0
    pending: int = 0


class ViolationsResponse(BaseModel):
    status: str
    violations: list


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/auth/login")
async def login(request: LoginRequest):
    user = db.get_user_by_username(request.username)
    if not user or not Database.verify_password(request.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    public_user = {"id": user["id"], "username": user["username"], "role": user["role"]}
    return {"token": create_token(public_user), "user": public_user}


@app.get("/auth/me")
async def me(user: dict = Depends(get_current_user)):
    return {"user": user}


@app.get("/users")
async def list_users(user: dict = Depends(require_roles("admin"))):
    return {"users": db.list_users()}


@app.post("/users")
async def create_user(request: UserCreateRequest, user: dict = Depends(require_roles("admin"))):
    if request.role not in {"viewer", "reviewer", "admin"}:
        raise HTTPException(status_code=400, detail="Invalid role")
    try:
        user_id = db.add_user(request.username, request.password, request.role)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not create user: {exc}")
    return {"status": "success", "id": user_id}


# Stats endpoint
@app.get("/stats", response_model=StatsResponse)
async def get_stats():
    """Get dashboard statistics."""
    stats = db.get_stats()
    return StatsResponse(
        total_violations=stats.get("total", 0),
        helmet_detections=stats.get("helmet", 0),
        no_helmet_detections=stats.get("no_helmet", 0),
        total_fines=stats.get("total_fines", 0),
        approved=stats.get("approved", 0),
        rejected=stats.get("rejected", 0),
        pending=stats.get("pending", 0),
    )


# Upload video endpoint
@app.post("/upload-video")
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """Upload and process video file."""
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # Create uploads directory
    upload_dir = BASE_DIR / "uploads"
    upload_dir.mkdir(exist_ok=True)

    # Generate unique filename
    video_id = str(uuid.uuid4())
    video_path = upload_dir / f"{video_id}.{ext}"

    # Save file
    try:
        content = await file.read()
        with open(video_path, "wb") as f:
            f.write(content)
        logger.info(f"Saved uploaded video: {video_path}")
    except Exception as e:
        logger.error(f"Failed to save video: {e}")
        raise HTTPException(status_code=500, detail="Failed to save video file")

    # Process video in background
    background_tasks.add_task(process_video_task, str(video_path), video_id)

    return JSONResponse({
        "status": "success",
        "message": "Video uploaded successfully",
        "video_id": video_id,
        "video_path": str(video_path)
    })


async def process_video_task(video_path: str, video_id: str):
    """Background task to process video."""
    try:
        processor = get_processor()

        def progress_callback(progress):
            logger.info(f"[{video_id}] Processing: {progress}%")

        result = processor.process_video(
            video_path,
            progress_callback=progress_callback
        )
        logger.info(f"[{video_id}] Processing complete: {result}")

    except Exception as e:
        logger.error(f"[{video_id}] Processing failed: {e}")


# Get violations endpoint
@app.get("/violations", response_model=ViolationsResponse)
async def get_violations(
    limit: int = Query(default=100, le=500),
    offset: int = Query(default=0, ge=0),
    violation_type: Optional[str] = None
):
    """Get all violations with pagination."""
    if violation_type:
        violations = db.get_violations_by_type(violation_type)
    else:
        violations = db.get_violations(limit=limit, offset=offset)

    for v in violations:
        if isinstance(v.get('timestamp'), datetime):
            v['timestamp'] = v['timestamp'].isoformat()
        if isinstance(v.get('created_at'), datetime):
            v['created_at'] = v['created_at'].isoformat()

    return ViolationsResponse(status="success", violations=violations)


# Get violation by ID
@app.get("/violations/{violation_id}")
async def get_violation(violation_id: int):
    """Get a single violation by ID."""
    violation = db.get_violation_by_id(violation_id)
    if not violation:
        raise HTTPException(status_code=404, detail="Violation not found")
    if isinstance(violation.get('timestamp'), datetime):
        violation['timestamp'] = violation['timestamp'].isoformat()
    if isinstance(violation.get('created_at'), datetime):
        violation['created_at'] = violation['created_at'].isoformat()

    return {"status": "success", "violation": violation}


# Get violation image
@app.get("/images/{violation_id}")
async def get_violation_image(violation_id: int):
    """Get violation image by ID."""
    violation = db.get_violation_by_id(violation_id)
    if not violation:
        raise HTTPException(status_code=404, detail="Violation not found")

    image_path = violation.get('image_path')
    if not image_path or not Path(image_path).exists():
        raise HTTPException(status_code=404, detail="Image not found")

    return FileResponse(image_path)


# Send email endpoint
@app.post("/send-email")
async def send_violation_email(
    request: EmailRequest,
    user: dict = Depends(require_roles("reviewer", "admin"))
):
    """Send violation report via email."""
    # Get violation data
    violation = db.get_violation_by_id(request.violation_id)
    if not violation:
        raise HTTPException(status_code=404, detail="Violation not found")

    # Convert datetime to string
    if isinstance(violation.get('timestamp'), datetime):
        violation['timestamp'] = violation['timestamp'].isoformat()

    # Send email
    email_service = get_email_service()
    result = email_service.send_violation_report(request.email, violation)

    if result["status"] == "success":
        return JSONResponse(result)
    else:
        status_code = 400 if result.get("error_type") in {"config", "auth"} else 500
        raise HTTPException(status_code=status_code, detail=result["message"])


@app.get("/reports/{violation_id}", response_class=HTMLResponse)
async def export_violation_report(violation_id: int):
    violation = db.get_violation_by_id(violation_id)
    if not violation:
        raise HTTPException(status_code=404, detail="Violation not found")
    return HTMLResponse(build_report_html(violation))


# Delete violation endpoint
@app.delete("/violations/{violation_id}")
async def delete_violation(
    violation_id: int,
    user: dict = Depends(require_roles("admin"))
):
    """Delete a violation record."""
    success = db.delete_violation(violation_id)
    if not success:
        raise HTTPException(status_code=404, detail="Violation not found")
    return {"status": "success", "message": "Violation deleted"}


@app.patch("/violations/{violation_id}/review")
async def review_violation(
    violation_id: int,
    request: ReviewRequest,
    user: dict = Depends(require_roles("reviewer", "admin"))
):
    if request.status not in {"pending", "approved", "rejected"}:
        raise HTTPException(status_code=400, detail="Invalid status")
    success = db.update_violation_status(
        violation_id,
        request.status,
        reviewed_by=user["username"],
        notes=request.notes,
    )
    if not success:
        raise HTTPException(status_code=404, detail="Violation not found")
    return {"status": "success", "message": "Review updated"}


# Model info endpoint
@app.get("/model-info")
async def get_model_info():
    """Get model information."""
    profile = {
        "label": "Bike Helmet",
        "model_path": get_model_handler().model_path,
        "violation_class": "no_helmet",
        "compliant_class": "helmet",
        "violation_threshold": get_model_handler().violation_threshold,
        "compliant_threshold": get_model_handler().helmet_threshold,
        "class_mapping": get_model_handler().class_mapping,
    }
    model_handler = get_model_handler()
    return {
        "status": "success",
        "mode": "helmet",
        "mode_label": profile["label"],
        "model_loaded": bool(model_handler and model_handler.model is not None),
        "violation_confidence_threshold": model_handler.violation_threshold,
        "helmet_confidence_threshold": model_handler.helmet_threshold,
        "classes": list(model_handler.class_mapping.values()),
        "violation_class": model_handler.violation_class_name,
        "compliant_class": model_handler.compliant_class_name,
        "supported_modes": [{"mode": "helmet", "label": "Bike Helmet"}],
    }


# Upload and detect image endpoint
@app.post("/upload-image")
async def upload_image(
    file: UploadFile = File(...),
):
    """Upload a single image and run detection."""

    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    allowed_image_ext = {"jpg", "jpeg", "png", "bmp", "webp"}
    if ext not in allowed_image_ext:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_image_ext)}"
        )

    # Create uploads directory
    upload_dir = BASE_DIR / "uploads"
    upload_dir.mkdir(exist_ok=True)

    # Generate unique filename
    image_id = str(uuid.uuid4())
    image_path = upload_dir / f"{image_id}.{ext}"

    # Save file
    try:
        content = await file.read()
        with open(image_path, "wb") as f:
            f.write(content)
        logger.info(f"Saved uploaded image: {image_path}")
    except Exception as e:
        logger.error(f"Failed to save image: {e}")
        raise HTTPException(status_code=500, detail="Failed to save image file")

    # Run detection
    try:
        profile = {
            "compliant_class": "helmet",
            "violation_class": "no_helmet",
        }
        model_handler = get_model_handler()

        # Read and preprocess image
        import cv2
        frame = cv2.imread(str(image_path))
        if frame is None:
            raise ValueError(f"Could not read image")

        # Run detection
        detections = model_handler.detect(frame)

        # Draw detections on image
        for det in detections:
            x1, y1, x2, y2 = [int(x) for x in det["bbox"]]
            class_name = det["class_name"]
            confidence = det["confidence"]

            # Colors: green for compliant classes, red for violations
            if class_name == profile["compliant_class"]:
                color = (0, 255, 0)  # Green
            else:
                color = (0, 0, 255)  # Red

            # Draw rectangle
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            # Draw label
            label = f"{class_name} {confidence:.2f}"
            cv2.putText(frame, label, (x1, y1 - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        # Save result image
        result_path = OUTPUT_DIR / "violations" / f"result_{image_id}.jpg"
        result_path.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(result_path), frame):
            logger.warning(f"Failed to write annotated result image: {result_path}")

        # Determine if violation for the active mode
        violation_class = profile["violation_class"]
        compliant_class = profile["compliant_class"]
        has_violation = any(d["class_name"] == violation_class for d in detections)
        violation_type = violation_class if has_violation else compliant_class
        plate = None
        if has_violation:
            try:
                plate = detect_plate_text(frame)
            except Exception as ocr_error:
                logger.warning(f"OCR failed for image {image_id}: {ocr_error}")
        law = get_violation_law(violation_type) if has_violation else get_violation_law(compliant_class)
        violation_id = None

        # Save to database if violation
        if has_violation:
            try:
                violation_id = db.add_violation(
                    violation_type=violation_class,
                    timestamp=datetime.now(),
                    image_path=str(result_path),
                    plate=plate,
                    confidence=max((d["confidence"] for d in detections if d["class_name"] == violation_class), default=0),
                    fine_amount=law["fine_amount"],
                    law_section=law["law_section"],
                    law_description=law["law_description"],
                )
            except Exception as save_error:
                logger.error(f"Failed to save violation record for image {image_id}: {save_error}")

        return JSONResponse({
            "status": "success",
            "detections": detections,
            "violation_detected": has_violation,
            "violation_type": violation_type if has_violation else None,
            "result_image": str(result_path),
            "result_image_url": f"/result-image/{image_id}",
            "image_id": image_id,
            "violation_id": violation_id,
            "plate": plate,
            "fine_amount": law["fine_amount"] if has_violation else 0,
            "law_section": law["law_section"] if has_violation else None,
            "law_description": law["law_description"] if has_violation else None,
        })

    except Exception as e:
        logger.error(f"Detection failed: {e}")
        raise HTTPException(status_code=500, detail=f"Detection failed: {str(e)}")


@app.get("/result-image/{image_id}")
async def get_result_image(image_id: str):
    result_path = OUTPUT_DIR / "violations" / f"result_{image_id}.jpg"
    if not result_path.exists():
        raise HTTPException(status_code=404, detail="Result image not found")
    return FileResponse(result_path)


# Run server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
