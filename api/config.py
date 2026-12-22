"""Reads environment variables once. Nothing else in the app touches os.environ.

Locally, uvicorn loads .env for us (--env-file .env). On Vercel the variables
are provided directly, so this module never imports dotenv.
"""
import os

DEFAULT_DATABASE_URL = "sqlite:///./oja.db"

# `or` (not a default argument) so an empty value in .env falls back too.
DATABASE_URL = os.environ.get("DATABASE_URL") or DEFAULT_DATABASE_URL

SUPABASE_URL = os.environ.get("VITE_SUPABASE_URL", "")
SUPABASE_JWKS_URL = os.environ.get("SUPABASE_JWKS_URL", "")

# Vercel says which kind of deployment this is: "production", "preview" or "development".
# Empty when the app runs anywhere else (locally, in tests).
VERCEL_ENV = os.environ.get("VERCEL_ENV", "")
PRODUCTION = "production"

TEST_KEY_PREFIX = "sk_test_"
LIVE_KEY_PREFIX = "sk_live_"


def usable_paystack_key(key: str, vercel_env: str) -> str:
    """The Paystack secret key this deployment may use.

    A live key takes real money, so it only works on Vercel's production deployment.
    Anywhere else (a preview, a laptop, a test run) a live key is dropped and payments
    stay off, so a key copied into the wrong place can never charge anyone.
    """
    if key.startswith(LIVE_KEY_PREFIX) and vercel_env != PRODUCTION:
        return ""
    return key


def paystack_mode(key: str) -> str:
    """"live", "test" or "off", for the health check. Never shows the key itself."""
    if key.startswith(LIVE_KEY_PREFIX):
        return "live"
    if key.startswith(TEST_KEY_PREFIX):
        return "test"
    return "off"


PAYSTACK_SECRET_KEY = usable_paystack_key(os.environ.get("PAYSTACK_SECRET_KEY", ""), VERCEL_ENV)

MAILGUN_API_KEY = os.environ.get("MAILGUN_API_KEY", "")
MAILGUN_DOMAIN = os.environ.get("MAILGUN_DOMAIN", "")
MAILGUN_API_BASE = os.environ.get("MAILGUN_API_BASE", "https://api.mailgun.net")
MAILGUN_FROM = os.environ.get("MAILGUN_FROM", "")

# The six made-up launch brands (see api/visibility.py). Set HIDE_DEMO_BRANDS=true to take
# them off the shop, the bag and checkout without deleting them. Off unless set.
HIDE_DEMO_BRANDS = os.environ.get("HIDE_DEMO_BRANDS", "").strip().lower() in ("1", "true", "yes")

# Shown in emails and on the site for help, deletion and return requests.
CONTACT_EMAIL = os.environ.get("VITE_CONTACT_EMAIL", "")

APP_URL = os.environ.get("APP_URL", "")
# Vercel gives every preview its own address, without the https://.
VERCEL_URL = os.environ.get("VERCEL_URL", "")
LOCAL_APP_URL = "http://localhost:5173"


def app_base_url() -> str:
    """Where Paystack sends the shopper back to: production, a preview, or the local dev server."""
    if APP_URL:
        return APP_URL.rstrip("/")
    if VERCEL_URL:
        return f"https://{VERCEL_URL}"
    return LOCAL_APP_URL

# Vercel sets VERCEL=1 for every deployment.
ON_VERCEL = bool(os.environ.get("VERCEL"))
