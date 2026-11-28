import json
import logging
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from flask import current_app


logger = logging.getLogger(__name__)


def _send_email(to_email, subject, text_body, html_body):
    """Send email through Brevo HTTPS API."""
    api_key = os.getenv("BREVO_API_KEY")
    sender = os.getenv("EMAIL_FROM")

    if not api_key:
        raise RuntimeError(
            "SheDefender email service is not configured. "
            "Please configure BREVO_API_KEY in Render."
        )

    if not sender:
        raise RuntimeError(
            "SheDefender email sender is not configured. "
            "Please configure EMAIL_FROM in Render."
        )

    payload = {
        "sender": {
            "email": sender,
            "name": "SheDefender",
        },
        "to": [
            {
                "email": to_email,
            }
        ],
        "subject": subject,
        "textContent": text_body,
        "htmlContent": html_body,
    }

    request = Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=20) as response:
            response_body = response.read().decode("utf-8", errors="replace")
            logger.info(
                "Brevo email sent successfully to %s. Response: %s",
                to_email,
                response_body,
            )

    except HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        logger.error(
            "Brevo email delivery failed. HTTP %s: %s",
            exc.code,
            error_body,
        )
        raise RuntimeError(
            f"SheDefender could not send the email through Brevo (HTTP {exc.code})."
        ) from exc

    except (URLError, TimeoutError) as exc:
        logger.error("Could not reach Brevo email service: %s", exc)
        raise RuntimeError(
            "SheDefender could not reach the Brevo email service."
        ) from exc


def _otp_content(otp_code, expiry_minutes, purpose):
    purpose = (purpose or "REGISTER").upper()

    if purpose == "ADMIN_SETUP":
        subject = "Verify initial SheDefender administrator setup"
        heading = "Administrator email verification"
        instruction = (
            "Use this one-time code to verify the initial administrator email "
            "and finish secure setup."
        )

    elif purpose == "PASSWORD_RESET":
        subject = "Reset your SheDefender password"
        heading = "Password reset"
        instruction = "Use this one-time code to reset your password."

    elif purpose == "RESPONDER_SETUP":
        subject = "Complete your SheDefender responder account"
        heading = "Community responder account setup"
        instruction = (
            "An administrator invited you. Open SheDefender, choose the "
            "Responder tab, select Set up account, then enter this code "
            "and create your password."
        )

    else:
        subject = "Verify your SheDefender email address"
        heading = "Email verification"
        instruction = (
            "Use this one-time code to verify your email address."
        )

    text_body = (
        f"{instruction}\n\nYour SheDefender code is {otp_code}. "
        f"It expires in {int(expiry_minutes)} minutes and can only be used once. "
        "If you did not request this, ignore this email."
    )

    html_body = f"""
      <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;color:#202124">
        <h2>SheDefender {heading}</h2>
        <p>{instruction}</p>
        <p style="font-size:32px;font-weight:bold;letter-spacing:8px">{otp_code}</p>
        <p>This code expires in {int(expiry_minutes)} minutes and can only be used once.</p>
        <p>If you did not request this, ignore this email.</p>
      </div>
    """

    return subject, text_body, html_body


def send_otp_email(email, otp_code, expiry_minutes=5, purpose="REGISTER"):
    subject, text_body, html_body = _otp_content(
        otp_code,
        expiry_minutes,
        purpose,
    )

    _send_email(email, subject, text_body, html_body)

    return {
        "success": True,
        "message": "Verification email sent successfully.",
    }


def send_emergency_alert_emails(
    emails,
    user_name,
    latitude,
    longitude,
    created_at,
):
    """Send a separate SOS alert to each trusted contact."""
    from html import escape
    from backend.app.utils.time_utils import india_time

    recipients = list(
        dict.fromkeys(
            email for email in emails if email
        )
    )

    if not recipients:
        return 0

    when = india_time(created_at).strftime(
        "%d %b %Y, %I:%M:%S %p IST"
    )

    safe_name = escape(
        str(user_name or "SheDefender user")
    )

    maps_url = (
        f"https://www.google.com/maps?q="
        f"{float(latitude):.6f},{float(longitude):.6f}"
    )

    subject = "SheDefender emergency SOS alert"

    text_body = (
        "A person in your trusted safety circle activated an emergency SOS. "
        "Please contact them and seek local emergency assistance if needed.\n\n"
        f"Name: {user_name}\n"
        f"Time: {when}\n"
        f"Coordinates: {latitude}, {longitude}\n"
        f"Map: {maps_url}\n\n"
        "This is an automated application alert, not a verified "
        "emergency-services dispatch."
    )

    html_body = f"""
      <div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#202124">
        <h2 style="color:#b91c1c">SheDefender Emergency SOS</h2>

        <p>
          A person in your trusted safety circle activated an emergency SOS.
          Please contact them and seek local emergency assistance if needed.
        </p>

        <p>
          <strong>Name:</strong> {safe_name}<br>
          <strong>Time:</strong> {escape(when)}
        </p>

        <p>
          <strong>GPS:</strong>
          {float(latitude):.6f}, {float(longitude):.6f}
        </p>

        <p>
          <a href="{maps_url}">
            Open reported location in Maps
          </a>
        </p>

        <p style="font-size:12px;color:#666">
          This is an automated application alert, not a verified
          emergency-services dispatch.
        </p>
      </div>
    """

    sent = 0

    for email in recipients:
        try:
            _send_email(
                email,
                subject,
                text_body,
                html_body,
            )
            sent += 1

        except Exception:
            current_app.logger.exception(
                "Could not send SOS alert to one trusted contact."
            )

    return sent


def send_sos_alert_emails(recipients, subject, text_body, html_body):
    """Send SOS alert emails to trusted contacts."""

    sent = 0

    for email in recipients:
        try:
            _send_email(
                email,
                subject,
                text_body,
                html_body,
            )
            sent += 1

        except Exception:
            current_app.logger.exception(
                "Could not send SOS alert to one trusted contact."
            )

    return sent