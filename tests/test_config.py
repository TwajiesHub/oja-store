"""The Paystack key guard: a live key only ever works on Vercel's production deployment."""
import pytest

from api.config import paystack_mode, usable_paystack_key

LIVE = "sk_live_example"
TEST = "sk_test_example"


@pytest.mark.parametrize("vercel_env", ["preview", "development", ""])
def test_live_key_is_dropped_outside_production(vercel_env):
    assert usable_paystack_key(LIVE, vercel_env) == ""


def test_live_key_works_on_production():
    assert usable_paystack_key(LIVE, "production") == LIVE


@pytest.mark.parametrize("vercel_env", ["production", "preview", "development", ""])
def test_test_key_works_everywhere(vercel_env):
    assert usable_paystack_key(TEST, vercel_env) == TEST


@pytest.mark.parametrize("key, mode", [(LIVE, "live"), (TEST, "test"), ("", "off"), ("nonsense", "off")])
def test_paystack_mode_names_the_kind_of_key(key, mode):
    assert paystack_mode(key) == mode
