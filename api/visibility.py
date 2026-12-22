"""Which brands the shop shows and sells.

The six launch brands in scripts/seed_data.py are made up. Before real payments they are
hidden, not deleted: the brands, products and past orders stay in the database, and turning
HIDE_DEMO_BRANDS off brings them back. Like an inactive product, a hidden demo item is cleared
from shoppers' saved bags the next time they load them, so nobody keeps a line they can't buy. Every catalogue, bag and checkout query asks `brand_on_sale()` instead of
checking `Brand.is_active` on its own, so the flag can't be missed in one place.
"""
from sqlalchemy import and_
from sqlalchemy.sql.elements import ColumnElement

from api import config
from api.models import Brand

# Must match the brand slugs in scripts/seed_data.py (tests check this).
DEMO_BRAND_SLUGS = ("danfo", "elu", "kade", "ivie", "kofa", "oke")


def brand_on_sale() -> ColumnElement[bool]:
    """SQL condition: the brand is active and, while demo brands are hidden, not a demo brand."""
    if config.HIDE_DEMO_BRANDS:
        return and_(Brand.is_active, Brand.slug.not_in(DEMO_BRAND_SLUGS))
    return Brand.is_active


def demo_brands_status() -> str:
    """"hidden" or "shown", for the health check."""
    return "hidden" if config.HIDE_DEMO_BRANDS else "shown"
