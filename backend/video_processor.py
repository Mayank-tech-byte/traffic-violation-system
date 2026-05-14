"""Video processing module for traffic violation detection."""
import cv2
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Callable, List, Dict, Any
import time

from model_handler import get_model_handler, ModelHandler
from database import db
from config import FRAME_SKIP, SAVE_INTERVAL, OUTPUT_DIR, IMAGE_SIZE, DEFAULT_DETECTION_MODE, DETECTION_PROFILES
from law_rules import get_violation_law
from ocr_service import detect_plate_text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VideoProcessor:
    """Handles video processing and violation detection."""

    def __init__(self, model_handler: ModelHandler = None, mode: str = DEFAULT_DETECTION_MODE):
        self.mode = (mode or DEFAULT_DETECTION_MODE).strip().lower()
        if self.mode not in DETECTION_PROFILES:
            raise ValueError(f"Unsupported detection mode: {self.mode}")
        self.profile = DETECTION_PROFILES[self.mode]
        self.model_handler = model_handler or get_model_handler(self.mode)
        self.last_save_time = {}
        self.save_interval = SAVE_INTERVAL

    def draw_detections(self, frame, detections: List[Dict[str, Any]]) -> None:
        """Draw bounding boxes and labels on frame."""
        for det in detections:
            x1, y1, x2, y2 = [int(x) for x in det["bbox"]]
            class_name = det["class_name"]
            confidence = det["confidence"]

            # Colors: green for compliant classes, red for violations
            if class_name == self.profile["compliant_class"]:
                color = (0, 255, 0)  # Green
            else:
                color = (0, 0, 255)  # Red

            # Draw rectangle
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            # Draw label
            label = f"{class_name} {confidence:.2f}"
            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            label_y = max(y1, label_size[1] + 10)

            # Background for text
            cv2.rectangle(frame, (x1, label_y - label_size[1] - 10),
                         (x1 + label_size[0], label_y), color, -1)

            # Text
            cv2.putText(frame, label, (x1, label_y - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    def save_violation_image(self, frame, video_path: str = None) -> Optional[str]:
        """Save violation image with timestamp."""
        try:
            timestamp = datetime.now()
            filename = f"violation_{timestamp.strftime('%Y%m%d_%H%M%S')}.jpg"
            output_dir = Path(OUTPUT_DIR) / "violations"
            output_dir.mkdir(parents=True, exist_ok=True)
            filepath = output_dir / filename

            # Resize for saving
            save_frame = cv2.resize(frame, (800, 600))

            # Add timestamp
            time_text = timestamp.strftime("%Y-%m-%d %H:%M:%S")
            cv2.putText(save_frame, time_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            cv2.imwrite(str(filepath), save_frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
            logger.info(f"Saved violation image: {filepath}")
            return str(filepath)
        except Exception as e:
            logger.error(f"Failed to save violation image: {e}")
            return None

    def should_save_violation(self, video_path: str) -> bool:
        """Check if enough time has passed since last save."""
        current_time = time.time()
        if video_path not in self.last_save_time:
            self.last_save_time[video_path] = 0
            return True

        if current_time - self.last_save_time[video_path] >= self.save_interval:
            self.last_save_time[video_path] = current_time
            return True
        return False

    def process_video(self, video_path: str,
                     progress_callback: Optional[Callable] = None,
                     violation_callback: Optional[Callable] = None) -> Dict[str, Any]:
        """
        Process video file and detect violations.

        Args:
            video_path: Path to video file
            progress_callback: Function to call with progress updates (0-100)
            violation_callback: Function to call when violation detected

        Returns:
            Dictionary with processing results
        """
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        duration = total_frames / fps if fps > 0 else 0

        logger.info(f"Processing video: {total_frames} frames, {fps:.2f} FPS, {duration:.1f}s")

        violations_detected = 0
        compliant_detections = 0
        violation_detections = 0
        processed_frames = 0
        violation_class = self.profile["violation_class"]
        compliant_class = self.profile["compliant_class"]

        try:
            frame_idx = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                # Skip frames for performance
                if frame_idx % FRAME_SKIP == 0:
                    # Run detection
                    detections = self.model_handler.detect(frame)

                    # Count detections
                    for det in detections:
                        if det["class_name"] == compliant_class:
                            compliant_detections += 1
                        elif det["class_name"] == violation_class:
                            violation_detections += 1

                            # Check for violations in the active mode
                            if self.should_save_violation(video_path):
                                # Draw detections on frame
                                self.draw_detections(frame, detections)

                                # Save violation image
                                image_path = self.save_violation_image(frame, video_path)
                                if image_path:
                                    # Save to database
                                    timestamp = datetime.now()
                                    law = get_violation_law(violation_class)
                                    plate = detect_plate_text(frame)
                                    violation_id = db.add_violation(
                                        violation_type=violation_class,
                                        timestamp=timestamp,
                                        image_path=image_path,
                                        plate=plate,
                                        confidence=det["confidence"],
                                        video_path=str(video_path),
                                        fine_amount=law["fine_amount"],
                                        law_section=law["law_section"],
                                        law_description=law["law_description"],
                                    )
                                    violations_detected += 1

                                    if violation_callback:
                                        violation_callback({
                                            "type": violation_class,
                                            "timestamp": timestamp.isoformat(),
                                            "image_path": image_path,
                                            "plate": plate,
                                            "confidence": det["confidence"]
                                        })

                    processed_frames += 1

                # Update progress
                if progress_callback and total_frames > 0:
                    progress = int((frame_idx / total_frames) * 100)
                    progress_callback(progress)

                frame_idx += 1

        finally:
            cap.release()

        logger.info(
            f"Processing complete. Violations: {violations_detected}, "
            f"{compliant_class}: {compliant_detections}, {violation_class}: {violation_detections}"
        )

        return {
            "total_frames": total_frames,
            "processed_frames": processed_frames,
            "violations_detected": violations_detected,
            "helmet_detections": compliant_detections if compliant_class == "helmet" else 0,
            "no_helmet_detections": violation_detections if violation_class == "no_helmet" else 0,
            "fps": fps,
            "duration": duration
        }

    def process_single_frame(self, frame) -> List[Dict[str, Any]]:
        """Process a single frame and return detections."""
        return self.model_handler.detect(frame)


# Global processor instance
processor = None


def get_processor(mode: str = DEFAULT_DETECTION_MODE) -> VideoProcessor:
    """Get or create global video processor."""
    global processor
    requested_mode = (mode or DEFAULT_DETECTION_MODE).strip().lower()
    if processor is None or getattr(processor, "mode", None) != requested_mode:
        processor = VideoProcessor(mode=requested_mode)
    return processor
