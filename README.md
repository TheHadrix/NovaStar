# Northstar Commerce

A monolithic Django e-commerce starter with traditional SSR templates, HTMX/Alpine enhancements, customer account flows, support tickets, and fully custom customer/admin panels.

## Included modules

- Product catalog with categories, tags, search, filtering, pagination, reviews, and wishlist support
- Cart and guided 3-step checkout with coupon handling and simulated payment results
- Customer account area with dashboard, profile settings, address book, order history, and support access
- Custom admin operations panel with real sidebar navigation and management pages for products, categories, orders, customers, coupons, reviews, and support tickets
- Rate limiting on login, signup, coupon apply, and ticket creation endpoints
- Demo seed command to populate the store with products, customers, orders, reviews, coupons, and tickets

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_store
python manage.py runserver
```

Open:

- Storefront: `http://127.0.0.1:8000/`
- Customer panel: `http://127.0.0.1:8000/account/dashboard/`
- Admin panel: `http://127.0.0.1:8000/admin/`

## Demo credentials after `seed_store`

- Admin: `admin` / `admin12345`
- Customer: `customer1` / `demo12345`
