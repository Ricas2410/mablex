

# **8. Full Sitemap**

A complete, scalable sitemap covering current and future pages.

---

## **8.1 Public Pages**

### **Home**

`/`

### **Shop**

`/shop` – main listing
`/shop/category/<slug>` – category listing
`/shop/<product-slug>` – product details

### **Search**

`/search?q=<query>`

### **Authentication**

* `/login`
* `/register`
* `/logout`
* `/forgot-password`
* `/reset-password/<token>`

### **Account**

`/account` – dashboard
`/account/orders`
`/account/orders/<order-id>`
`/account/profile`
`/account/addresses`
`/account/wishlist`

### **Cart & Checkout**

* `/cart`
* `/checkout`
* `/checkout/success`
* `/order-tracking` (search by order number)

### **Static Pages**

* `/about`
* `/contact`
* `/terms`
* `/privacy`
* `/faqs`

---

## **8.2 Admin Pages**

*(General, no technical specifics, just for documentation)*

### **Admin Dashboard**

`/admin/dashboard`

### **Management Pages**

* Products
* Categories
* Orders
* Users
* Reviews
* Discounts / Coupons
* Homepage banners
* Delivery settings
* System logs

---

# **9. Wireframe Descriptions**

Below are **text-based wireframes** describing layout, structure, spacing, and UI expectations.
These ensure AI generations using Windsurf/Claude/GPT **do not create raw, ugly, unstyled forms**.

---

# **9.1 Home Page Wireframe**

```
-------------------------------------------------------
| Sticky Header (Logo | Search Bar | Account | Cart ) |
-------------------------------------------------------

Hero Banner Section
- Full-width image
- Clear CTA: “Shop Now”
- Optional rotating image slider

Featured Categories (Grid: 2–4 columns)
- Category card (image + name)
- Rounded corners (lg / xl)
- Hover elevation (shadow-md)

Flash Sales / Deals Section (Optional)
- Horizontal scroll carousel
- Product cards with discount badges

Featured Products Section
- 3–5 products per row
- Uniform card design:
  - Product Image (square ratio)
  - Name
  - Price + old price (if discount)
  - Add to Cart button (small)

Newsletter Subscription Banner
- Simple, modern email input with rounded borders

Footer
- Links: About, Contact, Terms, Privacy
- Social media icons
```

---

# **9.2 Shop / Category Page Wireframe**

```
-------------------------------------------------------
| Sticky Header with Search, Account, Cart            |
-------------------------------------------------------

Breadcrumbs (Home > Category)

Two-Column Layout:
-------------------------------------------
| Left Sidebar Filters | Product Grid     |
-------------------------------------------

Left Sidebar (fixed width)
- Collapsible filters:
  - Price slider
  - Brand
  - Size
  - Color (swatches)
  - Rating
- Clean, minimal, no clutter

Product Grid
- 3–5 cards per row depending on screen
- Infinite scroll or pagination
- Sorting dropdown: Newest / Price / Popular

Bottom Section:
- Pagination controls
```

---

# **9.3 Product Detail Page (PDP) Wireframe**

```
--------------------------------------------------------
| Sticky Header                                         |
--------------------------------------------------------

Two-Column Layout:
--------------------------------------------------------
| Left: Image Gallery | Right: Product Info             |
--------------------------------------------------------

Image Section:
- Large main image
- Thumbnail carousel
- Zoom on hover

Product Info:
- Title
- Price + discount badge
- Ratings + reviews count
- Short description
- Variation pickers:
  - Sizes (buttons)
  - Colors (swatches)
- Quantity selector
- Add to Cart (primary button)
- Add to Wishlist (icon)
- Delivery estimate

Tabs Section:
- Product description
- Reviews
- Shipping & returns

Related Products
- 4–6-product horizontal carousel
```

---

# **9.4 Cart Page Wireframe**

```
--------------------------------------------------------
| Sticky Header                                         |
--------------------------------------------------------

Cart Items List (Stacked Cards)
- Image
- Name
- Variation selected
- Price
- Quantity stepper
- Remove button

Order Summary (Sidebar)
- Subtotal
- Shipping estimate
- Discount code input
- Total (bold)
- Checkout Button (full width, primary)

Recommended Products (optional)
```

---

# **9.5 Checkout Page Wireframe**

```
--------------------------------------------------------
| Sticky Header                                         |
--------------------------------------------------------

Three-Step Form (Multi-section Layout)

1. Customer Information
- Name, Email, Phone number (styled inputs)
- Login suggestion for returning users

2. Shipping Address
- Region / City / Address fields
- Delivery options (if available)

3. Payment
- Paystack card option
- Mobile Money options
- Order review box (summary)

Place Order Button
- Prominent, full width, sticky on mobile
```

---

# **9.6 Order Tracking Page Wireframe**

```
Search Bar: Enter Order Number

Tracking Progress:
- Step indicators with icons:
  [Processing] → [Packed] → [Shipped] → [Out for Delivery] → [Delivered]

Order Details Card:
- Items
- Delivery address
- Estimated delivery date
- Contact support link
```

---

# **10. Tech Stack Overview**

This aligns with your original intentions and ensures modern scalability.

---

## **10.1 Frontend**

* **HTML5 + Tailwind CSS**

  * Use Tailwind for all spacing, grids, typography, buttons, cards
  * No default browser forms or raw HTML UI
  * Require rounded corners (`rounded-lg`, `rounded-xl`)
  * Require modern shadows (`shadow`, `shadow-md`, `shadow-lg`)
  * Use responsive classes: `sm:`, `md:`, `lg:`, `xl:`

* **JavaScript (Vanilla or Alpine.js)**

* **Optional SPA Framework:** React (if needed later)

---

## **10.2 Backend**

* **Django 5+**
* Django ORM
* Django Template Engine **OR** DRF (for API-first architecture)

---

## **10.3 Authentication**

* Django AllAuth
* Optional: JWT (with DRF)

---

## **10.4 Database**

* PostgreSQL (recommended for transactions & scalability)

---

## **10.5 Payments**

* Paystack (Card & Mobile Money)
* MTN Mobile Money API (optional future integration)

---

## **10.6 Media & Storage**

* Cloud storage (Cloudinary, AWS S3, DigitalOcean Spaces)
* CDN for product images

---

## **10.7 Background Tasks**

* Celery + Redis (for emails, notifications, async tasks)

---

## **10.8 Deployment**

* **Fly.io** (Primary deployment platform)
* Gunicorn WSGI server
* WhiteNoise for static files
* PostgreSQL via Fly.io Postgres
* Environment secrets via `fly secrets set`

---

## **10.9 Environment Configuration**

### Development
* **Database**: SQLite (local file)
* **Debug**: True
* **Media**: Local filesystem or Cloudinary
* **Email**: Console backend or SMTP

### Production (Fly.io)
* **Database**: PostgreSQL (Fly.io managed)
* **Debug**: False
* **Media**: Cloudinary (required)
* **Email**: SMTP (production email service)
* **Static**: WhiteNoise with compression

### Required Environment Variables (Fly.io Secrets)
```
DATABASE_URL=postgres://...
SECRET_KEY=your-production-secret-key
CLOUDINARY_URL=cloudinary://...
PAYSTACK_SECRET_KEY=sk_live_...
PAYSTACK_PUBLIC_KEY=pk_live_...
EMAIL_HOST=smtp.example.com
EMAIL_HOST_USER=your-email@example.com
EMAIL_HOST_PASSWORD=your-password
EMAIL_PORT=587
ADMIN_EMAIL=admin@mablex.store
```

---

## **10.10 Email Notifications**

### Admin Notifications
* **New Order**: Sent immediately when order is placed
* **Low Stock Alert**: When product stock falls below threshold
* **New User Registration**: Optional notification

### Customer Notifications
* **Order Confirmation**: Sent after successful payment
* **Order Status Update**: Shipped, Delivered, etc.
* **Password Reset**: Secure token-based reset link
* **Welcome Email**: On registration (optional)

---

# **11. UI Requirements (IMPORTANT)**

These instructions prevent AI agents from generating unstyled, raw pages:

### **General UI Rules**

* Minimum card rounding: **`rounded-lg` or `rounded-xl`**

* Buttons must use Tailwind classes:

  * `bg-black text-white py-3 px-4 rounded-lg hover:bg-gray-800`
  * OR brand colors you define

* Input fields must use:

  ```
  class="w-full border border-gray-300 rounded-lg px-4 py-3 focus:ring-2 focus:ring-black focus:outline-none"
  ```

* Layout spacing:

  * Outer pages: `px-4 sm:px-6 lg:px-12`
  * Sections: `py-8` or `py-12`

* Product images:

  * Always square ratio: `aspect-square object-cover`

* Product cards must include:

  * Rounded corners
  * Shadow
  * Hover elevation: `hover:shadow-lg hover:-translate-y-1 transition`

* No raw tables for layout

* No Bootstrap usage

* No default browser forms

### **Typography**

* Headings: `font-semibold`, `tracking-tight`
* Body: `font-normal`, `text-gray-600`
