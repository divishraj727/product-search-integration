"""

This code handles OAuth 2.0 client credentials token acquisition with automatic
caching and refresh, and normalized search results.


"""
import base64
import logging
import random

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

TOKEN_CACHE_KEY = "ebay_access_token"
TOKEN_BUFFER_SECONDS = 60  

CONDITION_MAP = {
    "NEW": "1000",
    "LIKE_NEW": "1500",
    "VERY_GOOD": "2000",
    "GOOD": "2500",
    "ACCEPTABLE": "3000",
    "FOR_PARTS": "7000",
}


class EbayAPIError(Exception):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def _base_url() -> str:
    env = getattr(settings, "EBAY_ENVIRONMENT", "sandbox")
    if env == "production":
        return "https://api.ebay.com"
    return "https://api.sandbox.ebay.com"


def get_access_token() -> str:
  
    cached_token = cache.get(TOKEN_CACHE_KEY)
    if cached_token:
        return cached_token

    client_id = settings.EBAY_CLIENT_ID
    client_secret = settings.EBAY_CLIENT_SECRET

    if not client_id or not client_secret:
        raise EbayAPIError(
            "eBay credentials are not configured. Set EBAY_CLIENT_ID and "
            "EBAY_CLIENT_SECRET in your .env file.",
            status_code=500,
        )

    credentials = f"{client_id}:{client_secret}"
    encoded = base64.b64encode(credentials.encode()).decode()

    try:
        response = requests.post(
            f"{_base_url()}/identity/v1/oauth2/token",
            headers={
                "Authorization": f"Basic {encoded}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={
                "grant_type": "client_credentials",
                "scope": "https://api.ebay.com/oauth/api_scope",
            },
            timeout=10,
        )
        response.raise_for_status()
    except requests.exceptions.Timeout:
        raise EbayAPIError("eBay auth request timed out.", status_code=504)
    except requests.exceptions.HTTPError as exc:
        raise EbayAPIError(
            f"eBay auth failed: {exc.response.status_code} {exc.response.text}",
            status_code=502,
        ) from exc
    except requests.exceptions.ConnectionError as exc:
        raise EbayAPIError("Could not connect to eBay API.", status_code=503) from exc

    data = response.json()
    token = data["access_token"]
    expires_in = int(data.get("expires_in", 7200))
    ttl = max(expires_in - TOKEN_BUFFER_SECONDS, 1)

    cache.set(TOKEN_CACHE_KEY, token, ttl)
    logger.info("New eBay access token cached for %d seconds.", ttl)
    return token


def search_items(
    query: str,
    limit: int = 20,
    offset: int = 0,
    min_price: str | None = None,
    max_price: str | None = None,
    condition: str | None = None,
) -> dict:

    if getattr(settings, "EBAY_ENVIRONMENT", "sandbox") == "mock":
        return _mock_search(query, limit, offset, min_price, max_price, condition)

    token = get_access_token()

    params: dict = {
        "q": query,
        "limit": limit,
        "offset": offset,
    }

    filters = _build_filters(condition, min_price, max_price)
    if filters:
        params["filter"] = ",".join(filters)

    try:
        response = requests.get(
            f"{_base_url()}/buy/browse/v1/item_summary/search",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "X-EBAY-C-MARKETPLACE-ID": "EBAY_US",
            },
            params=params,
            timeout=15,
        )
        response.raise_for_status()
    except requests.exceptions.Timeout:
        raise EbayAPIError("eBay search request timed out.", status_code=504)
    except requests.exceptions.HTTPError as exc:
        status_code = exc.response.status_code
        # 401 means our cached token was invalidated; clear it so next call refreshes
        if status_code == 401:
            cache.delete(TOKEN_CACHE_KEY)
        raise EbayAPIError(
            f"eBay search error {status_code}: {exc.response.text}",
            status_code=502,
        ) from exc
    except requests.exceptions.ConnectionError as exc:
        raise EbayAPIError("Could not connect to eBay API.", status_code=503) from exc

    return _normalize(response.json(), offset=offset, limit=limit)


def _build_filters(condition: str | None, min_price: str | None, max_price: str | None) -> list[str]:
    filters = []

    if condition and condition.upper() in CONDITION_MAP:
        cid = CONDITION_MAP[condition.upper()]
        filters.append(f"conditionIds:{{{cid}}}")

    if min_price or max_price:
        lo = min_price or ""
        hi = max_price or ""
        filters.append(f"price:[{lo}..{hi}],priceCurrency:USD")

    return filters


def _normalize(data: dict, offset: int, limit: int) -> dict:
    items = []
    for item in data.get("itemSummaries", []):
        price_info = item.get("price", {})
        shipping = item.get("shippingOptions", [{}])[0]
        shipping_cost = shipping.get("shippingCost", {})

        items.append({
            "id": item.get("itemId", ""),
            "title": item.get("title", ""),
            "price": price_info.get("value", "N/A"),
            "currency": price_info.get("currency", "USD"),
            "condition": item.get("condition", "Unknown"),
            "condition_id": item.get("conditionId", ""),
            "image_url": item.get("image", {}).get("imageUrl", ""),
            "listing_url": item.get("itemWebUrl", ""),
            "location": item.get("itemLocation", {}).get("country", ""),
            "seller": item.get("seller", {}).get("username", ""),
            "shipping_cost": shipping_cost.get("value"),
            "shipping_currency": shipping_cost.get("currency", "USD"),
            "buying_options": item.get("buyingOptions", []),
        })

    total = data.get("total", 0)
    page = (offset // limit) + 1 if limit else 1

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "has_more": (offset + limit) < total,
    }


_MOCK_TEMPLATES = [
    {"title": "{q} Pro Max 256GB Unlocked Smartphone",          "price": 999.00, "condition": "New",       "condition_id": "1000", "seller": "tech_deals_us",    "shipping": "0.00"},
    {"title": "Brand New {q} - Sealed Box, Fast Shipping",      "price": 849.99, "condition": "New",       "condition_id": "1000", "seller": "quickship_store",  "shipping": "0.00"},
    {"title": "{q} - Excellent Condition, Fully Tested",        "price": 649.00, "condition": "Used",      "condition_id": "3000", "seller": "refurb_kings",     "shipping": "5.99"},
    {"title": "{q} Bundle with Accessories - Great Deal",       "price": 599.95, "condition": "Like New",  "condition_id": "1500", "seller": "bundle_barn",      "shipping": "0.00"},
    {"title": "Certified Refurbished {q} - 1 Year Warranty",   "price": 729.00, "condition": "New",       "condition_id": "1000", "seller": "certified_tech",   "shipping": "0.00"},
    {"title": "{q} - Minor Scratch, Works Perfectly",          "price": 479.50, "condition": "Used",      "condition_id": "3000", "seller": "savvy_seller_99",  "shipping": "3.99"},
    {"title": "{q} 128GB Space Gray - No Reserve",              "price": 399.00, "condition": "Used",      "condition_id": "3000", "seller": "auction_ace",      "shipping": "7.99"},
    {"title": "NEW {q} Factory Sealed - Ships Same Day",        "price": 1099.0, "condition": "New",       "condition_id": "1000", "seller": "sameday_gadgets",  "shipping": "0.00"},
    {"title": "{q} - For Parts or Repair (Cracked Screen)",    "price": 129.99, "condition": "For Parts", "condition_id": "7000", "seller": "parts_paradise",   "shipping": "4.50"},
    {"title": "{q} Very Good - Battery 95%, Unlocked",         "price": 569.00, "condition": "Very Good", "condition_id": "2000", "seller": "honest_grades",    "shipping": "0.00"},
    {"title": "Vintage {q} Collector Edition - Rare Find",     "price": 289.00, "condition": "Acceptable","condition_id": "3000", "seller": "retro_vault",      "shipping": "9.99"},
    {"title": "{q} with Original Box + All Accessories",       "price": 879.00, "condition": "Like New",  "condition_id": "1500", "seller": "full_kit_shop",    "shipping": "0.00"},
]

_MOCK_IMAGES = [
    "https://picsum.photos/seed/{seed}/300/300",
]

_TOTAL_MOCK = 120


def _mock_search(
    query: str,
    limit: int,
    offset: int,
    min_price: str | None,
    max_price: str | None,
    condition: str | None,
) -> dict:
    rng = random.Random(query.lower())  

    pool = []
    for i in range(_TOTAL_MOCK):
        tpl = _MOCK_TEMPLATES[i % len(_MOCK_TEMPLATES)]
        price = round(tpl["price"] * rng.uniform(0.85, 1.15), 2)
        cond_id = tpl["condition_id"]

        if min_price and price < float(min_price):
            continue
        if max_price and price > float(max_price):
            continue
        if condition and CONDITION_MAP.get(condition.upper()) != cond_id:
            continue

        pool.append({
            "id": f"v1|mock{i:04d}|0",
            "title": tpl["title"].replace("{q}", query.title()),
            "price": f"{price:.2f}",
            "currency": "USD",
            "condition": tpl["condition"],
            "condition_id": cond_id,
            "image_url": f"https://picsum.photos/seed/{query}{i}/300/300",
            "listing_url": f"https://www.ebay.com/sch/i.html?_nkw={query.replace(' ', '+')}",
            "location": rng.choice(["US", "US", "US", "CA", "GB"]),
            "seller": tpl["seller"],
            "shipping_cost": tpl["shipping"],
            "shipping_currency": "USD",
            "buying_options": ["FIXED_PRICE"],
        })

    total = len(pool)
    page_items = pool[offset: offset + limit]
    page = (offset // limit) + 1 if limit else 1

    return {
        "items": page_items,
        "total": total,
        "page": page,
        "limit": limit,
        "has_more": (offset + limit) < total,
    }
