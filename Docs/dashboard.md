
# **18. Custom Admin Dashboard – Mablex Store (Updated)**

## **18.1 Overview**

The custom admin dashboard is designed for **easy, professional, and mobile-friendly management** of Mablex Store.
It complements Django’s default admin (master) but is intended for day-to-day operations by store managers, marketing staff, and non-technical admins.

* **Dark Sidebar** for navigation
* **Category-specific product management** for clarity and easier workflow
* **Responsive tables and modals** for mobile and desktop
* **Analytics and KPIs** displayed on landing dashboard

## **18.2 Tech & Styling Guidelines**

* **Frontend:** Django Templates + Tailwind CSS
* **Charts/Graphs:** Chart.js or ApexCharts
* **Tables:** Tailwind + Alpine.js for filtering/sorting
* **Sidebar:** `bg-[#111827]` with hover highlight `bg-[#1F2937]`
* **Primary Buttons:** `bg-[#F59E0B] text-white rounded-lg hover:bg-amber-600`
* **Forms:** `rounded-lg shadow focus:ring-amber-500`

## **18.3 Layout**

```
-------------------------------------------------------------
| Top Navbar (Light)                                       |
| - Logo / Dashboard Title                                  |
| - User Profile Menu                                       |
| - Notifications                                           |
-------------------------------------------------------------
| Sidebar (Dark bg) | Main Content Area (Light bg)        |
|------------------|-------------------------------------|
| Dashboard         |                                     |
| Products          |  Analytics / Table / Forms          |
|   - Perfumes      |                                     |
|   - Creams        |                                     |
|   - Clothes       |                                     |
|       - Men       |                                     |
|       - Women     |                                     |
|   - Footwear      |                                     |
|   - Electronics   |                                     |
| Orders            |                                     |
| Users             |                                     |
| Reviews           |                                     |
| Coupons           |                                     |
| Banners           |                                     |
| Settings          |                                     |
```

---

## **18.4 Sidebar UI & Behavior**

* **Dark Background:** `bg-[#111827]`
* **Hover/Active Highlight:** `bg-[#1F2937]`
* **Expandable Submenus:** e.g., Clothes → Men/Women
* **Mobile Collapse:** Hamburger menu for small screens

**Sidebar Example Classes:**

```html
<div class="bg-[#111827] text-white w-64 min-h-screen flex flex-col">
  <div class="px-6 py-4 text-2xl font-bold">Mablex Admin</div>
  <ul class="flex-1">
    <li class="px-6 py-3 hover:bg-[#1F2937] rounded-lg">Dashboard</li>
    <li class="px-6 py-3 hover:bg-[#1F2937] rounded-lg">
      Products
      <ul class="pl-4 mt-2 space-y-1">
        <li class="hover:bg-[#1F2937] rounded-lg px-4 py-2">Perfumes</li>
        <li class="hover:bg-[#1F2937] rounded-lg px-4 py-2">Body Creams & Lotions</li>
        <li class="hover:bg-[#1F2937] rounded-lg px-4 py-2">Clothes</li>
        <li class="hover:bg-[#1F2937] rounded-lg px-4 py-2">Footwear</li>
        <li class="hover:bg-[#1F2937] rounded-lg px-4 py-2">Electronics</li>
      </ul>
    </li>
    <li class="px-6 py-3 hover:bg-[#1F2937] rounded-lg">Orders</li>
    <li class="px-6 py-3 hover:bg-[#1F2937] rounded-lg">Users</li>
    <li class="px-6 py-3 hover:bg-[#1F2937] rounded-lg">Reviews</li>
    <li class="px-6 py-3 hover:bg-[#1F2937] rounded-lg">Coupons</li>
    <li class="px-6 py-3 hover:bg-[#1F2937] rounded-lg">Banners</li>
    <li class="px-6 py-3 hover:bg-[#1F2937] rounded-lg">Settings</li>
  </ul>
</div>
```

---

## **18.5 Top Navbar**

* Light background (`bg-white`)
* Page title / breadcrumbs
* User avatar with dropdown (Profile / Logout)
* Notifications with badge

Example:

```html
<div class="bg-white shadow px-6 py-4 flex justify-between items-center">
  <h1 class="text-2xl font-semibold text-gray-900">Dashboard</h1>
  <div class="flex items-center gap-4">
    <button class="relative">🔔<span class="absolute top-0 right-0 bg-red-500 rounded-full text-xs px-1">3</span></button>
    <div class="flex items-center gap-2 cursor-pointer">👤 Admin <svg>▼</svg></div>
  </div>
</div>
```

---

## **18.6 Dashboard Landing Page**

**Widgets / Cards:**

* Total Sales Today / Month / Year
* Orders Overview (Pending, Shipped, Delivered, Cancelled)
* Total Products / Categories
* Total Users / New Signups

**Charts:**

* Sales by day/week/month (Line chart)
* Orders by status (Pie chart)
* Top-selling products (Bar chart)

**Table:** Recent Orders

* Columns: Order ID, Customer, Status, Total, Date, Actions

---

## **18.7 Category-Specific Product Management**

### **18.7.1 Concept**

* Each category has its own management page.
* Filters, columns, and fields **adjust dynamically** based on product type.
* Enhances usability for **non-technical admins**.

### **18.7.2 Category Examples**

| Category           | Relevant Fields                                  | Filters                    |
| ------------------ | ------------------------------------------------ | -------------------------- |
| Perfumes           | Name, SKU, Price, Stock, Images                  | Brand, Price, Stock        |
| Creams / Lotions   | Name, SKU, Price, Stock, Images                  | Price, Stock               |
| Clothes / Footwear | Name, SKU, Sizes, Colors, Price, Stock, Images   | Size, Color, Price, Stock  |
| Electronics        | Name, SKU, Specs, Price, Stock, Warranty, Images | Brand, Specs, Price, Stock |


---

### **18.7.4 Add / Edit Product Modal**

* Dynamically displays **relevant fields** for each category:

  * Clothes / Footwear → Size, Color
  * Electronics → Specifications
  * Creams → No size
* Image uploads support **drag & drop**
* Submit / Cancel buttons styled consistently

---

## **18.8 Orders Management Page**

* Filterable table: Order ID, Customer, Status, Total, Payment Method, Date
* Status Update dropdown: Processing, Packed, Shipped, Delivered, Cancelled
* Mobile-friendly scrollable table

---

## **18.9 Users & Reviews Management**

* Table structure for users: Name, Email, Orders Count, Last Login
* Reviews: Approve / Reject, filter by rating

---

## **18.10 Coupons & Banners**

* Category-neutral: One table for all coupons
* Banner carousel with upload modal
* Activate / Deactivate toggle

---

## **18.11 Settings Page**

* Store info, Payment settings, Delivery settings
* Admin user management

---

## **18.12 Admin UX Principles**

1. **Consistency:** Tables, buttons, forms, modals all follow the same Tailwind design system.
2. **Category-Specific Fields:** Prevents clutter and makes it easy for non-technical admins.
3. **Mobile-Friendly:** Responsive sidebar, scrollable tables, sticky headers.
4. **Interactive Feedback:** Hover states, active states, toast notifications.
5. **Quick Search:** Always visible search across tables.
6. **Analytics Dashboard:** KPIs and charts on landing page.

