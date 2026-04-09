# eBay Product Search Integration

A full-stack web app that connects to the eBay Browse API and lets users search for products in real time.

**Stack:** Python / Django · Django REST Framework · React · Vite

---

## Features

- Real-time search with **500 ms debounce** (avoids hitting the API on every keystroke)
- **OAuth 2.0 Client Credentials** flow handled entirely on the backend — credentials never reach the browser
- **Token caching** using Django's in-memory cache; the token is reused until 60 s before expiry, then auto-refreshed
- Filter by **condition** (New, Like New, Used, etc.) and **price range**
- **Pagination** with smart page-number ellipsis
- **Loading skeleton** cards while fetching; graceful empty and error states
- Normalized JSON response — the frontend never sees raw eBay payloads
- Unit + integration tests for backend logic and API views

---

## Prerequisites

| Tool | Version |
|------|---------|
| Python | ≥ 3.11 |
| Node.js | ≥ 18 |
| npm | ≥ 9 |

---

## Setup

### 1. Clone & configure environment

```bash
git clone <your-repo-url>
cd product_search_integration
```

#### Backend `.env`

```bash
cp backend/.env.example backend/.env
```

Edit `backend/.env`:

```env
EBAY_CLIENT_ID=your_ebay_client_id
EBAY_CLIENT_SECRET=your_ebay_client_secret
EBAY_ENVIRONMENT=sandbox          # or "production"
SECRET_KEY=any-long-random-string
DEBUG=True
```

#### Frontend `.env` (optional)

The Vite dev server proxies `/api` to `http://localhost:8000` automatically, so no frontend `.env` is needed during development.

---

### 2. Backend

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
python manage.py runserver
```

The API will be available at **http://localhost:8000**.

---

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## eBay Developer Account Setup

1. Register at [developer.ebay.com](https://developer.ebay.com)
2. Create an application → you'll receive a **Client ID** (App ID) and **Client Secret** (Cert ID)
3. Use **sandbox** credentials for testing; no purchases or live data are affected
4. The sandbox search endpoint may return limited or mock results — this is expected

---

## API Reference

### `GET /api/search`

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `q` | string | yes | Search keyword |
| `limit` | int | no | Results per page (1–50, default 20) |
| `offset` | int | no | Pagination offset (default 0) |
| `condition` | string | no | `NEW`, `LIKE_NEW`, `VERY_GOOD`, `GOOD`, `ACCEPTABLE`, `FOR_PARTS` |
| `min_price` | number | no | Minimum price (USD) |
| `max_price` | number | no | Maximum price (USD) |

**Example response:**

```json
{
  "items": [
    {
      "id": "v1|123456|0",
      "title": "Apple iPhone 15 Pro Max 256GB",
      "price": "1099.00",
      "currency": "USD",
      "condition": "New",
      "condition_id": "1000",
      "image_url": "https://i.ebayimg.com/...",
      "listing_url": "https://www.ebay.com/itm/...",
      "location": "US",
      "seller": "bestdeals_store",
      "shipping_cost": "0.00",
      "shipping_currency": "USD",
      "buying_options": ["FIXED_PRICE"]
    }
  ],
  "total": 10000,
  "page": 1,
  "limit": 20,
  "has_more": true
}
```

### `GET /api/conditions`

Returns the list of valid condition filter values.

---

## Running Tests

```bash
cd backend
pytest
```

Tests cover:
- Response normalization logic
- Filter building
- Token fetch and caching (with mocked HTTP)
- Search view validation (missing query, invalid filters)
- 401 → cache invalidation flow

---

## Project Structure

```
product_search_integration/
├── backend/
│   ├── ebay_search/          # Django project config
│   │   ├── settings.py
│   │   └── urls.py
│   ├── search/               # Search app
│   │   ├── ebay_client.py    # OAuth + eBay API client
│   │   ├── views.py          # REST endpoints
│   │   └── tests.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── hooks/
│   │   │   └── useSearch.js  # All search state + debounce
│   │   └── components/
│   │       ├── SearchBar.jsx
│   │       ├── Filters.jsx
│   │       ├── ProductCard.jsx
│   │       ├── ProductGrid.jsx
│   │       ├── Pagination.jsx
│   │       └── LoadingSpinner.jsx
│   ├── vite.config.js
│   └── .env.example
└── README.md
```

---

## Tradeoffs & Design Decisions

### Token caching
I used Django's built-in `LocMemCache` (in-process memory) rather than Redis. It's zero-dependency and sufficient for a single-process dev/demo setup. The tradeoff: if you run multiple gunicorn workers, each process has its own cache and will each fetch a token independently. For production, swap the `CACHES` setting to a Redis backend — no application code changes required.

### No database
This app is a pure API proxy; it has no persistent state. Dropping the database removes migration overhead, keeps the Docker footprint tiny, and removes an entire class of security surface. If you add features like saved searches or user accounts, add a database then.

### In-process debounce vs server-side rate limiting
Debouncing on the frontend reduces unnecessary API calls and improves UX. It is not a substitute for server-side rate limiting — in production I'd add `django-ratelimit` per IP to prevent abuse of the eBay quota.

### Response normalization
The `_normalize` function in `ebay_client.py` is a deliberate anti-leakage boundary. The frontend never sees eBay's raw schema; if eBay changes a field name we fix it in one place. It also lets us mock the API response cleanly in tests.

### Condition filter
eBay uses numeric condition IDs internally. I maintain a `CONDITION_MAP` dict in `ebay_client.py` that translates human-readable keys (e.g. `NEW`) to IDs (e.g. `1000`). The frontend just shows the human-readable labels.

---

## What I'd Improve With More Time

- **Redis token cache** — replace LocMemCache for multi-worker deployments
- **Server-side rate limiting** — `django-ratelimit` to protect the eBay quota
- **Infinite scroll** — replace pagination with an IntersectionObserver-based loader
- **Image optimization** — lazy-load with `<img loading="lazy">` and serve via a CDN proxy to avoid hotlinking
- **Error monitoring** — integrate Sentry for backend exception tracking
- **CI/CD** — GitHub Actions for lint, test, and deploy to Render/Railway
- **Type hints throughout** — the backend has them; add PropTypes or TypeScript to the frontend
- **Accessibility audit** — keyboard navigation, screen-reader focus management on search results update

---

## Bonus Features Implemented

- **Search debounce** (500 ms) to avoid unnecessary API calls
- **Filter by condition and price range**
- **Pagination** with ellipsis for large result sets
- **Backend unit + integration tests** with mocked HTTP responses
