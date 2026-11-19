
import os
from dotenv import load_dotenv

load_dotenv(
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', '.env')
    )
)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get(
        'SECRET_KEY',
        'LOCAL-ONLY-change-this-secret-key-before-deployment'
    )

    JWT_SECRET_KEY = os.environ.get(
        'JWT_SECRET_KEY',
        'LOCAL-ONLY-change-this-jwt-secret-before-deployment'
    )

    JWT_EXPIRATION_HOURS = int(
        os.environ.get('JWT_EXPIRATION_HOURS', 12)
    )

    # Local development uses SQLite.
    # Render will use Neon PostgreSQL through its DATABASE_URL variable.
    DATABASE_URL = os.environ.get(
        'DATABASE_URL',
        f"sqlite:///{os.path.join(BASE_DIR, '..', 'instance', 'shedefender.db')}"
    )

    # Convert PostgreSQL URLs to the Psycopg 3 SQLAlchemy driver.
    if DATABASE_URL.startswith('postgres://'):
        DATABASE_URL = DATABASE_URL.replace(
            'postgres://',
            'postgresql+psycopg://',
            1
        )
    elif DATABASE_URL.startswith('postgresql://'):
        DATABASE_URL = DATABASE_URL.replace(
            'postgresql://',
            'postgresql+psycopg://',
            1
        )

    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True
    }

    OTP_EXPIRY_MINUTES = int(
        os.environ.get('OTP_EXPIRY_MINUTES', 5)
    )

    OTP_MAX_ATTEMPTS = int(
        os.environ.get('OTP_MAX_ATTEMPTS', 5)
    )

    SMTP_HOST = os.environ.get(
        'SMTP_HOST',
        'smtp.gmail.com'
    )

    SMTP_PORT = int(
        os.environ.get('SMTP_PORT', 587)
    )

    SMTP_USERNAME = os.environ.get('SMTP_USERNAME')
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD')

    SMTP_SENDER_NAME = os.environ.get(
        'SMTP_SENDER_NAME',
        'SheDefender'
    )

    # Resend HTTP API works on free hosts that block outbound SMTP ports.
    RESEND_API_KEY = os.environ.get('RESEND_API_KEY')
    EMAIL_FROM = os.environ.get('EMAIL_FROM', 'SheDefender <onboarding@resend.dev>')

    HIGH_CRITICAL_INCIDENT_THRESHOLD = int(
        os.environ.get('HIGH_CRITICAL_INCIDENT_THRESHOLD', 10)
    )

    HIGH_WARNING_INCIDENT_THRESHOLD = int(
        os.environ.get('HIGH_WARNING_INCIDENT_THRESHOLD', 6)
    )

    MODERATE_INCIDENT_THRESHOLD = int(
        os.environ.get('MODERATE_INCIDENT_THRESHOLD', 3)
    )

    ZONE_CLUSTER_RADIUS_METERS = float(
        os.environ.get('ZONE_CLUSTER_RADIUS_METERS', 750.0)
    )

    SAFETY_ANALYSIS_DAYS = int(
        os.environ.get('SAFETY_ANALYSIS_DAYS', 7)
    )

    RESPONDER_AVG_SPEED_KMH = 20.0

    CORS_ORIGINS = os.environ.get(
        'CORS_ORIGINS',
        'http://localhost:5173,http://127.0.0.1:5173'
    )