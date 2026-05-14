"""YOLOv8 model handler for traffic violation detection modes."""
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple

from ultralytics import YOLO
import cv2
import numpy as np

from config import (
    DEFAULT_DETECTION_MODE,
    DETECTION_PROFILES,
    IMAGE_SIZE,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ModelHandler:
    """Handles YOLOv8 model loading and inference for a single mode."""

    def __init__(self, model_path: str = None, mode: str = None):
        self.mode = (mode or DEFAULT_DETECTION_MODE).strip().lower()
        if self.mode not in DETECTION_PROFILES:
            raise ValueError(f"Unsupported detection mode: {self.mode}")

        self.profile = DETECTION_PROFILES[self.mode]
        self.model_path = Path(model_path) if model_path else Path(self.profile["model_path"])
        self.model = None
        self.violation_threshold = float(self.profile["violation_threshold"])
        self.helmet_threshold = float(self.profile["compliant_threshold"])
        self.class_mapping = dict(self.profile["class_mapping"])
        self.violation_class_name = self.profile["violation_class"]
        self.compliant_class_name = self.profile["compliant_class"]
        self.load_model()

    def load_model(self):
        """Load the YOLOv8 model."""
        try:
            model_file = self.model_path
            if not model_file.exists():
                message = f"Model file not found at {self.model_path}"
                if self.mode == "helmet":
                    logger.warning(message)
                    logger.info("Using pretrained yolov8n.pt for demo purposes")
                    self.model = YOLO("yolov8n.pt")
                else:
                    raise FileNotFoundError(f"{message}. Train or place a model at this path before using this mode.")
            else:
                self.model = YOLO(str(model_file))
                logger.info(f"Loaded custom model for {self.mode} from {self.model_path}")

            model_names = getattr(self.model, "names", None)
            if isinstance(model_names, dict) and model_names:
                self.class_mapping = {int(k): str(v) for k, v in model_names.items()}
            logger.info(f"Active class mapping: {self.class_mapping}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise RuntimeError(f"Model loading failed: {e}")

    def get_threshold_for_class(self, class_name: str) -> float:
        """Return the configured confidence threshold for a class."""
        if class_name == self.violation_class_name:
            return self.violation_threshold
        if class_name == self.compliant_class_name:
            return self.helmet_threshold
        return max(self.violation_threshold, self.helmet_threshold)

    def preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """Preprocess frame for model input."""
        return frame

    def detect(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Perform detection on a frame.

        Returns list of detections with:
        - bbox: [x1, y1, x2, y2]
        - confidence: float
        - class_id: int
        - class_name: str
        """
        if self.model is None:
            raise RuntimeError("Model not loaded")

        # Preprocess
        resized_frame = self.preprocess_frame(frame)

        # Run inference. Ultralytics handles resizing/letterboxing internally,
        # preserving aspect ratio better than forcing every frame to 640x640.
        results = self.model(resized_frame, imgsz=IMAGE_SIZE[0], verbose=False)

        detections = []
        if len(results) > 0:
            result = results[0]
            boxes = result.boxes

            if boxes is not None and len(boxes) > 0:
                for box in boxes:
                    conf = float(box.conf[0])
                    class_id = int(box.cls[0])
                    class_name = self.class_mapping.get(class_id, f"class_{class_id}")

                    if conf < self.get_threshold_for_class(class_name):
                        continue

                    # Get bounding box coordinates
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()

                    detections.append({
                        "bbox": [float(x1), float(y1), float(x2), float(y2)],
                        "confidence": conf,
                        "class_id": class_id,
                        "class_name": class_name
                    })
            elif getattr(result, "probs", None) is not None:
                probs = result.probs
                top1 = int(getattr(probs, "top1", -1))
                conf = float(getattr(probs, "top1conf", 0.0))
                class_name = self.class_mapping.get(top1, f"class_{top1}")
                if top1 >= 0 and conf >= self.get_threshold_for_class(class_name):
                    height, width = frame.shape[:2]
                    detections.append({
                        "bbox": [0.0, 0.0, float(width), float(height)],
                        "confidence": conf,
                        "class_id": top1,
                        "class_name": class_name
                    })

        return detections

    def detect_from_image(self, image_path: str) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """Load image and run detection."""
        frame = cv2.imread(image_path)
        if frame is None:
            raise ValueError(f"Could not read image from {image_path}")
        detections = self.detect(frame)
        return frame, detections

    def get_violations(self, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Filter only violation detections for the active mode."""
        return [d for d in detections if d["class_name"] == self.violation_class_name]


# Global model instance
model_handler = None


def get_model_handler(mode: str = None) -> ModelHandler:
    """Get or create global model handler."""
    global model_handler
    requested_mode = (mode or DEFAULT_DETECTION_MODE).strip().lower()
    if requested_mode not in DETECTION_PROFILES:
        raise ValueError(f"Unsupported detection mode: {requested_mode}")

    if model_handler is None or getattr(model_handler, "mode", None) != requested_mode:
        model_handler = ModelHandler(mode=requested_mode)
    return model_handler
