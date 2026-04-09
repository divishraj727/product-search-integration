"""
Unit and integration tests for the search app.

Run with:
    pytest backend/
"""
import json
import pytest
import responses as responses_lib

from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient

from search.ebay_client import (
    get_access_token,
    search_items,
    _normalize,
    _build_filters,
    TOKEN_CACHE_KEY,
    EbayAPIError,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


FAKE_TOKEN_RESPONSE = {
    "access_token": "test-token-abc123",
    "expires_in": 7200,
    "token_type": "Application Access Token",
}

FAKE_SEARCH_RESPONSE = {
    "total": 2,
    "limit": 20,
    "offset": 0,
    "itemSummaries": [
        {
            "itemId": "v1|123|0",
            "title": "Apple iPhone 15 Pro",
            "price": {"value": "999.00", "currency": "USD"},
            "condition": "New",
            "conditionId": "1000",
            "image": {"imageUrl": "https://example.com/iphone.jpg"},
            "itemWebUrl": "https://www.ebay.com/itm/123",
            "itemLocation": {"country": "US"},
            "seller": {"username": "top_seller"},
            "shippingOptions": [{"shippingCost": {"value": "0.00", "currency": "USD"}}],
            "buyingOptions": ["FIXED_PRICE"],
        },
        {
            "itemId": "v1|456|0",
            "title": "Samsung Galaxy S24",
            "price": {"value": "799.00", "currency": "USD"},
            "condition": "Used",
            "conditionId": "3000",
            "image": {"imageUrl": "https://example.com/samsung.jpg"},
            "itemWebUrl": "https://www.ebay.com/itm/456",
            "itemLocation": {"country": "US"},
            "seller": {"username": "another_seller"},
            "shippingOptions": [],
            "buyingOptions": ["FIXED_PRICE"],
        },
    ],
}


# ---------------------------------------------------------------------------
# ebay_client unit tests
# ---------------------------------------------------------------------------

class TestNormalize:
    def test_basic_normalization(self):
        result = _normalize(FAKE_SEARCH_RESPONSE, offset=0, limit=20)
        assert result["total"] == 2
        assert result["page"] == 1
        assert result["limit"] == 20
        assert result["has_more"] is False
        assert len(result["items"]) == 2

    def test_item_fields(self):
        result = _normalize(FAKE_SEARCH_RESPONSE, offset=0, limit=20)
        item = result["items"][0]
        assert item["id"] == "v1|123|0"
        assert item["title"] == "Apple iPhone 15 Pro"
        assert item["price"] == "999.00"
        assert item["currency"] == "USD"
        assert item["condition"] == "New"
        assert item["image_url"] == "https://example.com/iphone.jpg"
        assert item["listing_url"] == "https://www.ebay.com/itm/123"
        assert item["shipping_cost"] == "0.00"

    def test_missing_shipping_handled(self):
        result = _normalize(FAKE_SEARCH_RESPONSE, offset=0, limit=20)
        item = result["items"][1]
        assert item["shipping_cost"] is None

    def test_has_more_true(self):
        data = dict(FAKE_SEARCH_RESPONSE, total=100)
        result = _normalize(data, offset=0, limit=20)
        assert result["has_more"] is True

    def test_pagination_page_calculation(self):
        result = _normalize(FAKE_SEARCH_RESPONSE, offset=40, limit=20)
        assert result["page"] == 3

    def test_empty_results(self):
        result = _normalize({"total": 0}, offset=0, limit=20)
        assert result["items"] == []
        assert result["total"] == 0
        assert result["has_more"] is False


class TestBuildFilters:
    def test_no_filters(self):
        assert _build_filters(None, None, None) == []

    def test_condition_filter(self):
        filters = _build_filters("NEW", None, None)
        assert filters == ["conditionIds:{1000}"]

    def test_price_range_both(self):
        filters = _build_filters(None, "100", "500")
        assert filters == ["price:[100..500],priceCurrency:USD"]

    def test_price_range_min_only(self):
        filters = _build_filters(None, "50", None)
        assert filters == ["price:[50..],priceCurrency:USD"]

    def test_price_range_max_only(self):
        filters = _build_filters(None, None, "200")
        assert filters == ["price:[..200],priceCurrency:USD"]

    def test_condition_and_price(self):
        filters = _build_filters("USED", "10", "100")
        # USED is not in map, so only price filter
        assert len(filters) == 1
        assert "price" in filters[0]

    def test_invalid_condition_ignored(self):
        filters = _build_filters("BROKEN", None, None)
        assert filters == []


class TestGetAccessToken:
    @responses_lib.activate
    def test_fetches_and_caches_token(self, settings):
        settings.EBAY_CLIENT_ID = "test-id"
        settings.EBAY_CLIENT_SECRET = "test-secret"
        settings.EBAY_ENVIRONMENT = "sandbox"

        responses_lib.add(
            responses_lib.POST,
            "https://api.sandbox.ebay.com/identity/v1/oauth2/token",
            json=FAKE_TOKEN_RESPONSE,
            status=200,
        )

        token = get_access_token()
        assert token == "test-token-abc123"
        assert cache.get(TOKEN_CACHE_KEY) == "test-token-abc123"

    @responses_lib.activate
    def test_uses_cache_on_second_call(self, settings):
        settings.EBAY_CLIENT_ID = "test-id"
        settings.EBAY_CLIENT_SECRET = "test-secret"
        settings.EBAY_ENVIRONMENT = "sandbox"

        responses_lib.add(
            responses_lib.POST,
            "https://api.sandbox.ebay.com/identity/v1/oauth2/token",
            json=FAKE_TOKEN_RESPONSE,
            status=200,
        )

        get_access_token()
        get_access_token()
        # Only one HTTP call should have been made
        assert len(responses_lib.calls) == 1

    def test_raises_when_credentials_missing(self, settings):
        settings.EBAY_CLIENT_ID = ""
        settings.EBAY_CLIENT_SECRET = ""

        with pytest.raises(EbayAPIError) as exc_info:
            get_access_token()
        assert exc_info.value.status_code == 500

    @responses_lib.activate
    def test_raises_on_auth_failure(self, settings):
        settings.EBAY_CLIENT_ID = "bad-id"
        settings.EBAY_CLIENT_SECRET = "bad-secret"
        settings.EBAY_ENVIRONMENT = "sandbox"

        responses_lib.add(
            responses_lib.POST,
            "https://api.sandbox.ebay.com/identity/v1/oauth2/token",
            json={"error": "invalid_client"},
            status=401,
        )

        with pytest.raises(EbayAPIError) as exc_info:
            get_access_token()
        assert exc_info.value.status_code == 502


# ---------------------------------------------------------------------------
# View integration tests
# ---------------------------------------------------------------------------

@pytest.mark.django_db(databases=[])
class TestSearchView:
    @responses_lib.activate
    def test_search_returns_results(self, client, settings):
        settings.EBAY_CLIENT_ID = "test-id"
        settings.EBAY_CLIENT_SECRET = "test-secret"
        settings.EBAY_ENVIRONMENT = "sandbox"

        responses_lib.add(
            responses_lib.POST,
            "https://api.sandbox.ebay.com/identity/v1/oauth2/token",
            json=FAKE_TOKEN_RESPONSE,
        )
        responses_lib.add(
            responses_lib.GET,
            "https://api.sandbox.ebay.com/buy/browse/v1/item_summary/search",
            json=FAKE_SEARCH_RESPONSE,
        )

        response = client.get("/api/search?q=iphone")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    def test_missing_query_returns_400(self, client):
        response = client.get("/api/search")
        assert response.status_code == 400
        assert "error" in response.json()

    def test_empty_query_returns_400(self, client):
        response = client.get("/api/search?q=   ")
        assert response.status_code == 400

    def test_invalid_condition_returns_400(self, client):
        response = client.get("/api/search?q=phone&condition=BROKEN")
        assert response.status_code == 400

    def test_invalid_price_returns_400(self, client):
        response = client.get("/api/search?q=phone&min_price=abc")
        assert response.status_code == 400

    def test_conditions_endpoint(self, client):
        response = client.get("/api/conditions")
        assert response.status_code == 200
        assert "NEW" in response.json()
