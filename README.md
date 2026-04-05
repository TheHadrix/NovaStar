# Northstar Commerce

A monolithic Django e-commerce starter with traditional SSR templates, HTMX/Alpine enhancements, customer account flows, support tickets, and an operations dashboard.

## Included modules

- Product catalog with categories, tags, search, filtering, pagination, reviews, and wishlist support
- Cart and guided 3-step checkout with coupon handling and simulated payment results
- Customer account area with dashboard, profile settings, address book, order history, and support access
- Admin analytics dashboard plus Django admin CRUD coverage for products, categories, tags, orders, users, reviews, coupons, and tickets
- Rate limiting on login, signup, coupon apply, and ticket creation endpoints

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open:

- Storefront: `http://127.0.0.1:8000/`
- Ops dashboard: `http://127.0.0.1:8000/admin/`
- Django admin CRUD: `http://127.0.0.1:8000/django-admin/`
