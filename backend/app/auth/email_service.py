import json
import smtplib
from email.message import EmailMessage
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from flask import current_app


def _send_email(to_email, subject, text_body, html_body):
    """Send via Resend HTTPS API in hosted environments; SMTP remains for local use."""
    api_key = current_app.config.get('RESEND_API_KEY')
    sender = current_app.config.get('EMAIL_FROM') or current_app.config.get('SMTP_USERNAME')

    if api_key:
        if not sender:
            raise RuntimeError('EMAIL_FROM is required when RESEND_API_KEY is configured.')
        payload = json.dumps({
            'from': sender,
            'to': [to_email],
            'subject': subject,
            'text': text_body,
            'html': html_body,
        }).encode('utf-8')
        request = Request(
            'https://api.resend.com/emails',
            data=payload,
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json',
                'User-Agent': 'SheDefender/1.0',
            },
            method='POST',
        )
        try:
            with urlopen(request, timeout=20) as response:
                if response.status not in (200, 201, 202):
                    raise RuntimeError(f'Resend returned HTTP {response.status}.')
            return
        except HTTPError as error:
            try:
                details = error.read().decode('utf-8', errors='replace')
            except Exception:
                details = str(error)
            current_app.logger.error(
                'Resend email delivery failed: HTTP %s: %s',
                error.code,
                details[:1000],
            )
            raise RuntimeError(
                f'SheDefender could not send the email through Resend (HTTP {error.code}).'
            ) from error
        except (URLError, TimeoutError) as error:
            current_app.logger.exception('Resend email delivery failed')
            raise RuntimeError('SheDefender could not reach the Resend email service.') from error

    # Local development fallback. Render Free blocks outbound SMTP ports.
    smtp_host = current_app.config.get('SMTP_HOST', 'smtp.gmail.com')
    smtp_port = int(current_app.config.get('SMTP_PORT', 587))
    smtp_username = current_app.config.get('SMTP_USERNAME')
    smtp_password = current_app.config.get('SMTP_PASSWORD')
    sender_name = current_app.config.get('SMTP_SENDER_NAME', 'SheDefender')
    if not smtp_username or not smtp_password:
        raise RuntimeError('Configure RESEND_API_KEY and EMAIL_FROM, or local SMTP credentials.')

    message = EmailMessage()
    message['Subject'] = subject
    message['From'] = f'{sender_name} <{smtp_username}>'
    message['To'] = to_email
    message.set_content(text_body)
    message.add_alternative(html_body, subtype='html')
    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(smtp_username, smtp_password)
            server.send_message(message)
    except Exception as error:
        current_app.logger.exception('SMTP email delivery failed')
        raise RuntimeError('Gmail could not send the email.') from error


def _otp_content(otp_code, expiry_minutes, purpose):
    purpose = (purpose or 'REGISTER').upper()
    if purpose == 'ADMIN_SETUP':
        subject = 'Verify initial SheDefender administrator setup'
        heading = 'Administrator email verification'
        instruction = 'Use this one-time code to verify the initial administrator email and finish secure setup.'
    elif purpose == 'PASSWORD_RESET':
        subject = 'Reset your SheDefender password'
        heading = 'Password reset'
        instruction = 'Use this one-time code to reset your password.'
    elif purpose == 'RESPONDER_SETUP':
        subject = 'Complete your SheDefender responder account'
        heading = 'Community responder account setup'
        instruction = 'An administrator invited you. Open SheDefender, choose the Responder tab, select Set up account, then enter this code and create your password.'
    else:
        subject = 'Verify your SheDefender email address'
        heading = 'Email verification'
        instruction = 'Use this one-time code to verify your email address.'

    text_body = (
        f'{instruction}\n\nYour SheDefender code is {otp_code}. '
        f'It expires in {int(expiry_minutes)} minutes and can only be used once. '
        'If you did not request this, ignore this email.'
    )
    html_body = f"""
      <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;color:#202124">
        <h2>SheDefender {heading}</h2><p>{instruction}</p>
        <p style="font-size:32px;font-weight:bold;letter-spacing:8px">{otp_code}</p>
        <p>This code expires in {int(expiry_minutes)} minutes and can only be used once.</p>
        <p>If you did not request this, ignore this email.</p>
      </div>
    """
    return subject, text_body, html_body


def send_otp_email(email, otp_code, expiry_minutes=5, purpose='REGISTER'):
    subject, text_body, html_body = _otp_content(otp_code, expiry_minutes, purpose)
    _send_email(email, subject, text_body, html_body)
    return {'success': True, 'message': 'Verification email sent successfully.'}


def send_emergency_alert_emails(emails, user_name, latitude, longitude, created_at):
    """Send a separate SOS alert to each trusted contact."""
    from html import escape
    from backend.app.utils.time_utils import india_time

    recipients = list(dict.fromkeys(email for email in emails if email))
    if not recipients:
        return 0

    when = india_time(created_at).strftime('%d %b %Y, %I:%M:%S %p IST')
    safe_name = escape(str(user_name or 'SheDefender user'))
    maps_url = f'https://www.google.com/maps?q={float(latitude):.6f},{float(longitude):.6f}'
    subject = 'SheDefender emergency SOS alert'
    text_body = (
        'A person in your trusted safety circle activated an emergency SOS. '
        'Please contact them and seek local emergency assistance if needed.\n\n'
        f'Name: {user_name}\nTime: {when}\n'
        f'Coordinates: {latitude}, {longitude}\nMap: {maps_url}\n\n'
        'This is an automated application alert, not a verified emergency-services dispatch.'
    )
    html_body = f"""
      <div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#202124">
        <h2 style="color:#b91c1c">SheDefender Emergency SOS</h2>
        <p>A person in your trusted safety circle activated an emergency SOS. Please contact them and seek local emergency assistance if needed.</p>
        <p><strong>Name:</strong> {safe_name}<br><strong>Time:</strong> {escape(when)}</p>
        <p><strong>GPS:</strong> {float(latitude):.6f}, {float(longitude):.6f}</p>
        <p><a href="{maps_url}">Open reported location in Maps</a></p>
        <p style="font-size:12px;color:#666">This is an automated application alert, not a verified emergency-services dispatch.</p>
      </div>
    """

    sent = 0
    for email in recipients:
        try:
            _send_email(email, subject, text_body, html_body)
            sent += 1
        except Exception:
            current_app.logger.exception('Could not send SOS alert to one trusted contact.')
    return sent
