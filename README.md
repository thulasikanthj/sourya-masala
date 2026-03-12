## SOURYA MASALA – Flask E‑commerce Site

Tech stack: **Flask (Python)**, **MySQL**, **HTML/CSS/JS**.

### Features
- **Home page** with banner, best sellers, WhatsApp button.
- **Products page** with sizes (250g, 500g, 1kg), add to cart & buy now.
- **Cart system** with totals, remove item, cancel order, checkout button.
- **Checkout page** with customer details, order summary, total price, UPI / COD options and confirmation page.
- **User auth**: register, login, logout (MySQL users table).
- **Admin dashboard**: add products, edit prices, view & cancel orders.
- **Search bar** with search icon for products.
- **WhatsApp order button** using `https://wa.me` link.
- **SEO**: title, description, keywords and mobile‑friendly layout.

### Setup
1. Create and activate a virtualenv (optional but recommended).
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a MySQL database named `sourya_masala` (or change `DB_NAME` in environment).
4. Set environment variables (PowerShell example):
   ```powershell
   $env:DB_HOST="localhost"
   $env:DB_USER="root"
   $env:DB_PASSWORD="your_password"
   $env:DB_NAME="sourya_masala"
   $env:SECRET_KEY="your_secret_key"
   ```
5. Run the app:
   ```bash
   python app.py
   ```
6. Open `http://127.0.0.1:5000` in your browser.

