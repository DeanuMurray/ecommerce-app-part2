# eCommerce Application Part 2 — M06T07

Extends the eCommerce app with a RESTful API (Django REST Framework) and
Twitter/X integration that tweets when new stores or products are created.

## Project Structure

```
ecommerce_project/   ← Django config (settings, urls)
accounts/            ← Custom User model, registration, login
store/               ← Models, HTML views, REST API views, serializers, Twitter
  serializers.py     ← DRF ModelSerializers for Store, Product, Review
  api_views.py       ← REST API class-based views
  api_urls.py        ← /api/ URL patterns
  twitter.py         ← Tweepy wrapper (tweet_new_store / tweet_new_product)
  signals.py         ← Django signals that fire tweets after save
templates/           ← HTML templates
```

## Setup

```bash
git clone https://github.com/DeanuMurray/ecommerce-app-part2.git
cd ecommerce-app-part2
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env         # then fill in credentials
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Visit http://127.0.0.1:8000/

## Environment Variables

Copy `.env.example` to `.env` and fill in values:

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django secret key |
| `DB_NAME` | MariaDB database name (omit to use SQLite) |
| `DB_USER` / `DB_PASSWORD` | MariaDB credentials |
| `EMAIL_HOST` | SMTP host (omit to print emails to console) |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | SMTP credentials |
| `TWITTER_API_KEY` | Twitter/X API key |
| `TWITTER_API_SECRET` | Twitter/X API secret |
| `TWITTER_ACCESS_TOKEN` | Twitter/X access token |
| `TWITTER_ACCESS_SECRET` | Twitter/X access token secret |

Twitter credentials are optional. If not set, tweeting is silently skipped.

## REST API Endpoints

| Method | URL | Description | Auth |
|--------|-----|-------------|------|
| GET | `/api/vendors/` | List all vendors | None |
| GET | `/api/vendors/{id}/stores/` | List vendor's stores | None |
| POST | `/api/vendors/{id}/stores/` | Create a store | Vendor (JWT) |
| GET | `/api/stores/{id}/` | Store detail | None |
| PUT/PATCH | `/api/stores/{id}/` | Update store | Owner vendor |
| DELETE | `/api/stores/{id}/` | Delete store | Owner vendor |
| GET | `/api/stores/{id}/products/` | List products in store | None |
| POST | `/api/stores/{id}/products/` | Add product to store | Vendor (JWT) |
| GET | `/api/products/{id}/` | Product detail | None |
| GET | `/api/products/{id}/reviews/` | Product reviews | None |
| POST | `/api/token/` | Obtain JWT token pair | Username/password |
| POST | `/api/token/refresh/` | Refresh JWT token | Refresh token |

## Testing the API with Postman

1. POST to `/api/token/` with `{"username": "...", "password": "..."}` to get a JWT token
2. Add header `Authorization: Bearer <access_token>` to authenticated requests
