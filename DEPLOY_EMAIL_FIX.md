# SheDefender Email Deployment Note

The application keeps the existing OTP, registration, password-reset, responder setup, and SOS email workflows unchanged.

For hosted Render deployment, email uses the existing Resend HTTPS integration when `RESEND_API_KEY` is configured. Local Gmail SMTP remains available as the development fallback.

Required Render variables:
- `RESEND_API_KEY` = your Resend API key
- `EMAIL_FROM` = an allowed Resend sender
- `CORS_ORIGINS` = your Firebase Hosting URL

No API keys or other secrets are included in this package.
