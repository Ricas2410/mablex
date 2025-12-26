# Mablex Store - E-Commerce Platform

A full-featured e-commerce platform built with Django 5+ and Tailwind CSS.

## Features

### Customer Features
- **Product Browsing**: Shop by categories, search, filter by price/gender
- **Product Details**: Images, variations (size/color), reviews, related products
- **Shopping Cart**: Add/remove items, update quantities, apply coupons
- **Checkout**: Multi-step checkout with Paystack payment integration
- **Order Tracking**: Track order status by order number
- **User Accounts**: Registration, login, profile management
- **Wishlist**: Save favorite products
- **Address Book**: Manage multiple shipping addresses

### Admin Dashboard
- **Analytics**: Sales charts, order statistics, top products
- **Product Management**: CRUD operations, category-specific attributes
- **Order Management**: View orders, update status, track history
- **Customer Management**: View customer details and order history
- **Review Moderation**: Approve/reject product reviews
- **Coupon Management**: Create and manage discount codes
- **Banner Management**: Homepage hero banners

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Django 5.2+ |
| Frontend | Tailwind CSS + Alpine.js |
| Database (Dev) | SQLite |
| Database (Prod) | PostgreSQL |
| Media Storage | Cloudinary |
| Payments | Paystack |
| Email | SMTP |
| Deployment | Fly.io |

## Installation

### Prerequisites
- Python 3.11+
- pip

### Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd Mablex
```

2. **Create virtual environment**
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. **Run migrations**
```bash
python manage.py migrate
```

6. **Create superuser**
```bash
python manage.py createsuperuser
```

7. **Seed sample data (optional)**
```bash
python manage.py seed_data
```

8. **Run development server**
```bash
python manage.py runserver
```

## Configuration

### Environment Variables

```env
# Django
SECRET_KEY=your-secret-key
DEBUG=True
DJANGO_ENV=development

# Database (Production)
DATABASE_URL=postgres://user:pass@host:5432/dbname

# Cloudinary
CLOUDINARY_URL=cloudinary://api_key:api_secret@cloud_name

# Paystack
PAYSTACK_SECRET_KEY=sk_test_xxx
PAYSTACK_PUBLIC_KEY=pk_test_xxx

# Email
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

## Project Structure

```
Mablex/
├── accounts/          # User authentication & profiles
├── shop/              # Products, categories, reviews
├── cart/              # Shopping cart
├── orders/            # Order management & payments
├── dashboard/         # Admin dashboard
├── templates/         # HTML templates
├── static/            # Static files
├── mablex/            # Project settings
├── requirements.txt   # Dependencies
├── Dockerfile         # Production container
└── fly.toml           # Fly.io config
```

## URLs

### Public Routes
- `/` - Homepage
- `/shop/` - Product listing
- `/shop/category/<slug>/` - Category products
- `/shop/product/<slug>/` - Product detail
- `/shop/search/` - Search results
- `/cart/` - Shopping cart
- `/checkout/` - Checkout
- `/orders/track/` - Order tracking

### Account Routes
- `/accounts/login/` - Login
- `/accounts/signup/` - Registration
- `/account/` - Dashboard
- `/account/orders/` - Order history
- `/account/wishlist/` - Wishlist
- `/account/addresses/` - Address book

### Admin Routes
- `/admin/` - Django admin
- `/admin-dashboard/` - Custom dashboard

## Deployment

### Fly.io

1. **Install Fly CLI**
```bash
# Follow instructions at https://fly.io/docs/hands-on/install-flyctl/
```

2. **Login to Fly**
```bash
fly auth login
```

3. **Create app**
```bash
fly launch
```

4. **Set secrets**
```bash
fly secrets set SECRET_KEY=xxx
fly secrets set DATABASE_URL=xxx
fly secrets set PAYSTACK_SECRET_KEY=xxx
fly secrets set PAYSTACK_PUBLIC_KEY=xxx
# ... other secrets
```

5. **Deploy**
```bash
fly deploy
```

## License

MIT License

## Support

For support, email support@mablex.store

