"""HIDE_DEMO_BRANDS: the six made-up brands leave the shop, the bag and checkout, and nothing is deleted."""
import pytest
from sqlmodel import select

from api import config
from api.models import Brand, Product, Variant
from api.visibility import DEMO_BRAND_SLUGS
from scripts.init_db import seed
from scripts.seed_data import BRANDS
from tests.helpers import checkout, put_bag

# Kofa stands in for a real seller: renamed out of the demo list, it must stay on sale.
REAL_SLUG = "kofa-real"


@pytest.fixture
def seeded(session):
    seed(session)
    kofa = session.exec(select(Brand).where(Brand.slug == "kofa")).one()
    kofa.slug = REAL_SLUG
    session.add(kofa)
    session.commit()
    return session


@pytest.fixture
def hide_demo(monkeypatch):
    monkeypatch.setattr(config, "HIDE_DEMO_BRANDS", True)


def variant_of(session, product_slug: str) -> Variant:
    product = session.exec(select(Product).where(Product.slug == product_slug)).one()
    return session.exec(select(Variant).where(Variant.product_id == product.id).order_by(Variant.id)).first()


def test_demo_brand_slugs_match_the_seed_catalogue():
    assert set(DEMO_BRAND_SLUGS) == {brand[0] for brand in BRANDS}


def test_hidden_demo_brands_leave_the_brand_list(client, seeded, hide_demo):
    assert [b["slug"] for b in client.get("/api/brands").json()] == [REAL_SLUG]


def test_hidden_demo_brand_page_is_404(client, seeded, hide_demo):
    assert client.get("/api/brands/danfo").status_code == 404
    assert client.get(f"/api/brands/{REAL_SLUG}").status_code == 200


def test_hidden_demo_brands_leave_the_product_list(client, seeded, hide_demo):
    cards = client.get("/api/products").json()

    assert cards
    assert {card["brand"]["slug"] for card in cards} == {REAL_SLUG}


def test_hidden_demo_product_page_is_404(client, seeded, hide_demo):
    assert client.get("/api/products/oshodi-hoodie").status_code == 404
    assert client.get("/api/products/kano-leather-clutch").status_code == 200


def test_edits_keep_only_pieces_from_brands_on_sale(client, seeded, hide_demo):
    edits = client.get("/api/edits").json()

    # Owambe keeps the Kofa clutch; Harmattan has only demo pieces, so it drops out.
    assert {e["slug"]: e["piece_count"] for e in edits} == {"owambe": 1}
    items = client.get("/api/edits/owambe").json()["items"]
    assert [item["product"]["slug"] for item in items] == ["kano-leather-clutch"]
    assert client.get("/api/edits/harmattan").status_code == 404


def test_quote_lists_hidden_demo_variants_as_removed(client, seeded, hide_demo):
    hoodie = variant_of(seeded, "oshodi-hoodie")
    clutch = variant_of(seeded, "kano-leather-clutch")

    body = client.post("/api/bag/quote", json={"items": [
        {"variant_id": hoodie.id, "quantity": 1}, {"variant_id": clutch.id, "quantity": 1}]}).json()

    assert body["removed_variant_ids"] == [hoodie.id]
    assert [line["variant_id"] for line in body["lines"]] == [clutch.id]


def test_adding_a_hidden_demo_item_to_the_bag_is_404(client, seeded, auth, hide_demo):
    hoodie = variant_of(seeded, "oshodi-hoodie")

    response = client.post("/api/bag/items", json={"variant_id": hoodie.id, "quantity": 1}, headers=auth())

    assert response.status_code == 404


def test_checkout_refuses_a_bag_saved_before_demo_brands_were_hidden(client, seeded, auth, fake_paystack, monkeypatch):
    hoodie = variant_of(seeded, "oshodi-hoodie")
    put_bag(client, auth, [(hoodie.id, 1)])
    monkeypatch.setattr(config, "HIDE_DEMO_BRANDS", True)

    response = checkout(client, auth)

    assert response.status_code == 409
    assert fake_paystack.initialized == []


def test_hiding_demo_brands_deletes_nothing(client, seeded, hide_demo):
    client.get("/api/brands")

    assert len(seeded.exec(select(Brand)).all()) == 6


def test_demo_brands_show_when_the_flag_is_off(client, seeded):
    slugs = [b["slug"] for b in client.get("/api/brands").json()]

    assert "danfo" in slugs and REAL_SLUG in slugs


def test_health_reports_hidden_demo_brands(client, hide_demo):
    assert client.get("/api/health").json()["demo_brands"] == "hidden"


def test_paying_again_for_an_order_with_hidden_demo_items_is_409(client, seeded, auth, fake_paystack, monkeypatch):
    hoodie = variant_of(seeded, "oshodi-hoodie")
    put_bag(client, auth, [(hoodie.id, 1)])
    order_number = checkout(client, auth).json()["order_number"]
    monkeypatch.setattr(config, "HIDE_DEMO_BRANDS", True)

    response = client.post(f"/api/orders/{order_number}/pay", headers=auth())

    assert response.status_code == 409
    assert "no longer sold" in response.json()["detail"]
    assert len(fake_paystack.initialized) == 1  # only the first attempt, from checkout


def test_paying_again_for_an_order_from_a_brand_on_sale_still_works(client, seeded, auth, fake_paystack, hide_demo):
    clutch = variant_of(seeded, "kano-leather-clutch")
    put_bag(client, auth, [(clutch.id, 1)])
    order_number = checkout(client, auth).json()["order_number"]

    assert client.post(f"/api/orders/{order_number}/pay", headers=auth()).status_code == 200
