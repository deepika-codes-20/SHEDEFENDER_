import json
import logging
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from flask import current_app

logger = logging.getLogger(__name__)


def _send_email(to_email, subject, text_body, html_body):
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


def send_otp_email(to_email, otp):
    subject = "Verify your SheDefender email address"

    text_body = (
        "Use this one-time code to verify your email address. "
        f"Your SheDefender code is {otp}. "
        "It expires in 5 minutes and can only be used once. "
        "If you did not request this, ignore this email."
    )

    html_body = f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;color:#202124">
        <h2>Verify your SheDefender email address</h2>
        <p>Use this one-time code to verify your email address.</p>

        <div style="
            font-size:32px;
            font-weight:bold;
            letter-spacing:8px;
            text-align:center;
            padding:20px;
            margin:20px 0;
            background:#f5f5f5;
            border-radius:10px;
        ">
            {otp}
        </div>

        <p>This code expires in 5 minutes and can only be used once.</p>
        <p>If you did not request this, you can safely ignore this email.</p>

        <p>- SheDefender</p>
    </div>
    """

    _send_email(to_email, subject, text_body, html_body)


def send_sos_alert_emails(recipients, subject, text_body, html_body):
    sent = 0

    for email in recipients:
        try:
            _send_email(email, subject, text_body, html_body)
            sent += 1
        except Exception:
            current_app.logger.exception(
                "Could not send SOS alert to one trusted contact."
            )

    return sent