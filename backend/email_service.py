"""Email service for sending violation reports."""
import base64
import logging
import mimetypes
import re
from pathlib import Path
from typing import Optional

import requests

from config import (
    EMAIL_PROVIDER,
    SENDGRID_API_KEY,
    SENDGRID_FROM_EMAIL,
    SENDGRID_FROM_NAME,
    SENDGRID_BASE_URL,
)
from report_service import build_notification_text, build_report_html

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class EmailService:
    """Handles sending violation report emails through an API provider."""

    def __init__(self):
        self.provider = EMAIL_PROVIDER or "sendgrid"
        self.api_key = SENDGRID_API_KEY
        self.from_email = SENDGRID_FROM_EMAIL
        self.from_name = SENDGRID_FROM_NAME or "Traffic Violation System"
        self.base_url = SENDGRID_BASE_URL.rstrip("/")
        self.timeout = 30

    def is_configured(self) -> bool:
        """Check if the email provider is configured."""
        return bool(self.api_key and self.from_email)

    def _looks_like_placeholder(self, value: str) -> bool:
        if not value:
            return True
        lowered = value.strip().lower()
        return lowered.startswith("your_") or "example.com" in lowered or lowered in {"changeme", "change-me"}

    def is_valid_configuration(self) -> bool:
        """Check whether the configured values look usable."""
        return not (
            self._looks_like_placeholder(self.api_key)
            or self._looks_like_placeholder(self.from_email)
        )

    def _is_valid_recipient(self, email: str) -> bool:
        return bool(email and EMAIL_RE.match(email.strip()))

    def _build_sendgrid_payload(self, recipient_email: str, violation_data: dict) -> dict:
        subject = f"Traffic Violation Detected - {str(violation_data.get('type', 'Unknown')).upper()}"
        text_body = build_notification_text(violation_data)
        html_body = build_report_html(violation_data)

        payload = {
            "personalizations": [
                {
                    "to": [{"email": recipient_email}],
                    "subject": subject,
                }
            ],
            "from": {
                "email": self.from_email,
                "name": self.from_name,
            },
            "reply_to": {
                "email": self.from_email,
                "name": self.from_name,
            },
            "content": [
                {"type": "text/plain", "value": text_body},
                {"type": "text/html", "value": html_body},
            ],
        }

        image_path = violation_data.get("image_path")
        if image_path:
            img_file = Path(image_path)
            if img_file.exists():
                mime_type, _ = mimetypes.guess_type(str(img_file))
                mime_type = mime_type or "application/octet-stream"
                with open(img_file, "rb") as handle:
                    payload["attachments"] = [
                        {
                            "content": base64.b64encode(handle.read()).decode("ascii"),
                            "filename": img_file.name,
                            "type": mime_type,
                            "disposition": "attachment",
                        }
                    ]

        return payload

    def send_violation_report(self, recipient_email: str, violation_data: dict) -> dict:
        """Send violation report email using SendGrid's HTTP API."""
        if self.provider != "sendgrid":
            return {
                "status": "error",
                "error_type": "config",
                "message": "Email provider is not configured for SendGrid.",
            }

        if not self.is_configured():
            return {
                "status": "error",
                "error_type": "config",
                "message": "SendGrid is not configured. Set SENDGRID_API_KEY and SENDGRID_FROM_EMAIL in .env.",
            }

        if not self.is_valid_configuration():
            return {
                "status": "error",
                "error_type": "config",
                "message": (
                    "SendGrid credentials still look like placeholders. Replace SENDGRID_API_KEY with your real API key "
                    "and SENDGRID_FROM_EMAIL with a verified sender email."
                ),
            }

        if not self._is_valid_recipient(recipient_email):
            return {
                "status": "error",
                "error_type": "input",
                "message": "Enter a valid recipient email address.",
            }

        try:
            payload = self._build_sendgrid_payload(recipient_email.strip(), violation_data)
            response = requests.post(
                f"{self.base_url}/v3/mail/send",
                json=payload,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "traffic-violation-system/1.0",
                },
                timeout=self.timeout,
            )

            if response.status_code == 202:
                logger.info("Violation report sent to %s via SendGrid", recipient_email)
                return {
                    "status": "success",
                    "message": f"Email sent successfully to {recipient_email}",
                }

            try:
                error_payload = response.json()
            except Exception:
                error_payload = {"errors": [{"message": response.text}]}

            logger.error("SendGrid rejected email send: %s", error_payload)
            message = "Failed to send email through SendGrid."
            errors = error_payload.get("errors") if isinstance(error_payload, dict) else None
            if errors and isinstance(errors, list):
                first_error = errors[0] if errors else {}
                if isinstance(first_error, dict) and first_error.get("message"):
                    message = first_error["message"]
            return {
                "status": "error",
                "error_type": "provider",
                "message": message,
            }

        except requests.RequestException as exc:
            logger.error("SendGrid request failed: %s", exc)
            return {
                "status": "error",
                "error_type": "network",
                "message": f"SendGrid request failed: {str(exc)}",
            }
        except Exception as exc:
            logger.error("Failed to send email: %s", exc)
            return {
                "status": "error",
                "error_type": "unknown",
                "message": f"Failed to send email: {str(exc)}",
            }


# Global email service instance
email_service = EmailService()


def get_email_service() -> EmailService:
    """Get global email service instance."""
    return email_service
