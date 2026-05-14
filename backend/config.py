"""Configuration settings for the Traffic Violation Detection System."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Base paths
BASE_DIR = Path(__file__).parent.parent
MODEL_DIR = BASE_DIR / "model"
OUTPUT_DIR = BASE_DIR / "output"
DATASET_DIR = BASE_DIR / "dataset"

# Load environment variables from the project root so the backend sees the
# same .env file regardless of the current working directory.
load_dotenv(BASE_DIR / ".env")


def resolve_project_path(path_value: str) -> Path:
    """Resolve a path from env/config relative to the project root."""
    path = Path(path_value)
    if path.is_absolute():
        return path
    return BASE_DIR / path

# Model configuration
DEFAULT_DETECTION_MODE = "helmet"

HELMET_MODEL_PATH = resolve_project_path(
    os.getenv("HELMET_MODEL_PATH", str(MODEL_DIR / "helmet_detection" / "weights" / "best.pt"))
)

# Lower threshold for violation classes - catch more violations
# Higher threshold for compliant classes - avoid false positives
HELMET_VIOLATION_CONFIDENCE_THRESHOLD = float(os.getenv("HELMET_VIOLATION_CONFIDENCE_THRESHOLD", "0.35"))
HELMET_COMPLIANT_CONFIDENCE_THRESHOLD = float(os.getenv("HELMET_COMPLIANT_CONFIDENCE_THRESHOLD", "0.5"))

# Backward-compatible defaults used by parts of the app that still expect
# a single threshold pair.
VIOLATION_CONFIDENCE_THRESHOLD = float(os.getenv("VIOLATION_CONFIDENCE_THRESHOLD", str(HELMET_VIOLATION_CONFIDENCE_THRESHOLD)))
HELMET_CONFIDENCE_THRESHOLD = float(os.getenv("HELMET_CONFIDENCE_THRESHOLD", str(HELMET_COMPLIANT_CONFIDENCE_THRESHOLD)))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", str(HELMET_VIOLATION_CONFIDENCE_THRESHOLD)))
VIOLATION_THRESHOLD = VIOLATION_CONFIDENCE_THRESHOLD  # Alias for clarity

# Video processing
FRAME_SKIP = int(os.getenv("FRAME_SKIP", "5"))
SAVE_INTERVAL = int(os.getenv("SAVE_INTERVAL", "3"))  # seconds

# Detection profiles (must match training)
DETECTION_PROFILES = {
    "helmet": {
        "label": "Bike Helmet",
        "model_path": HELMET_MODEL_PATH,
        "compliant_class": "helmet",
        "violation_class": "no_helmet",
        "compliant_threshold": HELMET_COMPLIANT_CONFIDENCE_THRESHOLD,
        "violation_threshold": HELMET_VIOLATION_CONFIDENCE_THRESHOLD,
        "class_mapping": {0: "helmet", 1: "no_helmet"},
    },
}

SUPPORTED_DETECTION_MODES = tuple(DETECTION_PROFILES.keys())

# Legacy defaults retained for code paths that still import these names.
CLASS_NAMES = ["helmet", "no_helmet"]
CLASS_MAPPING = {0: "helmet", 1: "no_helmet"}

# Email configuration
EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "sendgrid").lower()
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
SENDGRID_FROM_EMAIL = os.getenv("SENDGRID_FROM_EMAIL", "")
SENDGRID_FROM_NAME = os.getenv("SENDGRID_FROM_NAME", "Traffic Violation System")
SENDGRID_BASE_URL = os.getenv("SENDGRID_BASE_URL", "https://api.sendgrid.com")
WHATSAPP_PHONE_NUMBER = os.getenv("WHATSAPP_PHONE_NUMBER", "")

# Auth
AUTH_SECRET_KEY = os.getenv("AUTH_SECRET_KEY", "change-this-secret-in-production")
DEFAULT_ADMIN_USERNAME = os.getenv("DEFAULT_ADMIN_USERNAME", "admin")
DEFAULT_ADMIN_PASSWORD = os.getenv("DEFAULT_ADMIN_PASSWORD", "admin123")

# Database
DATABASE_URL = os.getenv("DATABASE_URL", "violations.db")

# API Configuration
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# Allowed video extensions
ALLOWED_EXTENSIONS = {"mp4", "avi", "mov", "mkv"}

# Image settings
IMAGE_SIZE = (640, 640)
OUTPUT_IMAGE_QUALITY = 90
