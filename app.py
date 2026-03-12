import os
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify,
)
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from mysql.connector import Error


def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "sourya_masala"),
        )
        return conn
    except Error as e:
        print(f"Database connection error: {e}")
        return None


def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")

    @app.context_processor
    def inject_globals():
        return {
            "brand_name": "SOURYA MASALA",
        }

    # ---------- Helper functions ----------

    def get_products(search_query=None):
        conn = get_db_connection()
        if not conn:
            # Fallback static products if DB not available
            base_products = [
                ("Chilli Powder", "chilli-powder"),
                ("Turmeric Powder", "turmeric-powder"),
                ("Coriander Powder", "coriander-powder"),
                ("Sambar Powder", "sambar-powder"),
                ("Chicken Masala", "chicken-masala"),
                ("Garam Masala", "garam-masala"),
            ]
            products = []
            for idx, (name, slug) in enumerate(base_products, start=1):
                if search_query and search_query.lower() not in name.lower():
                    continue
                products.append(
                    {
                        "id": idx,
                        "name": name,
                        "slug": slug,
                        "base_price": 80 + idx * 10,
                        "image": f"/static/images/{slug}.jpg",
                    }
                )
            return products

        cursor = conn.cursor(dictionary=True)
        try:
            if search_query:
                cursor.execute(
                    "SELECT * FROM products WHERE name LIKE %s ORDER BY name ASC",
                    (f"%{search_query}%",),
                )
            else:
                cursor.execute("SELECT * FROM products ORDER BY name ASC")
            rows = cursor.fetchall()
            return rows
        except Error as e:
            print(f"Error fetching products: {e}")
            return []
        finally:
            cursor.close()
            conn.close()

    def get_product_by_slug(slug):
        conn = get_db_connection()
        if not conn:
            for p in get_products():
                if p["slug"] == slug:
                    return p
            return None
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM products WHERE slug = %s", (slug,))
            return cursor.fetchone()
        except Error as e:
            print(f"Error fetching product by slug: {e}")
            return None
        finally:
            cursor.close()
            conn.close()

    def init_db():
        conn = get_db_connection()
        if not conn:
            return
        cursor = conn.cursor()

        # Users
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                is_admin TINYINT(1) DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Products
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                slug VARCHAR(120) NOT NULL UNIQUE,
                base_price DECIMAL(10,2) NOT NULL,
                image VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Orders
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                customer_name VARCHAR(150),
                phone VARCHAR(20),
                address TEXT,
                payment_method VARCHAR(50),
                total_amount DECIMAL(10,2),
                status VARCHAR(50) DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )

        # Order items
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS order_items (
                id INT AUTO_INCREMENT PRIMARY KEY,
                order_id INT NOT NULL,
                product_id INT NOT NULL,
                weight VARCHAR(20),
                quantity INT NOT NULL,
                price DECIMAL(10,2) NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
            """
        )

        # Seed initial products if table empty
        cursor.execute("SELECT COUNT(*) FROM products")
        count = cursor.fetchone()[0]
        if count == 0:
            products_seed = [
                ("Chilli Powder", "chilli-powder", 120),
                ("Turmeric Powder", "turmeric-powder", 90),
                ("Coriander Powder", "coriander-powder", 100),
                ("Sambar Powder", "sambar-powder", 130),
                ("Chicken Masala", "chicken-masala", 140),
                ("Garam Masala", "garam-masala", 150),
            ]
            cursor.executemany(
                "INSERT INTO products (name, slug, base_price, image) "
                "VALUES (%s, %s, %s, %s)",
                [
                    (
                        name,
                        slug,
                        price,
                        f"/static/images/{slug}.jpg",
                    )
                    for (name, slug, price) in products_seed
                ],
            )
            conn.commit()

        conn.commit()
        cursor.close()
        conn.close()

    # Initialize DB when app starts (best-effort)
    with app.app_context():
        try:
            init_db()
        except Exception as e:
            print(f"DB init failed: {e}")

    # ---------- Routes ----------

    @app.route("/")
    def home():
        featured_products = get_products()[:4]
        return render_template("home.html", products=featured_products)

    @app.route("/products")
    def products():
        q = request.args.get("q", "").strip()
        products = get_products(q if q else None)
        return render_template("products.html", products=products, query=q)

    @app.route("/product/<slug>")
    def product_detail(slug):
        product = get_product_by_slug(slug)
        if not product:
            flash("Product not found.", "warning")
            return redirect(url_for("products"))
        return render_template("product_detail.html", product=product)

    @app.route("/search")
    def search():
        q = request.args.get("q", "").strip()
        products = get_products(q if q else None)
        return render_template("products.html", products=products, query=q)

    @app.route("/cart")
    def cart():
        cart_items = session.get("cart", [])
        total = sum(item["price"] * item["quantity"] for item in cart_items)
        return render_template("cart.html", cart_items=cart_items, total=total)

    @app.route("/add_to_cart", methods=["POST"])
    def add_to_cart():
        product_id = int(request.form.get("product_id"))
        name = request.form.get("name")
        weight = request.form.get("weight")
        base_price = float(request.form.get("price"))

        # Derive price based on selected weight
        multiplier_map = {
            "250g": 1.0,
            "500g": 1.8,
            "1kg": 3.4,
        }
        multiplier = multiplier_map.get(weight, 1.0)
        price = round(base_price * multiplier, 2)

        cart_items = session.get("cart", [])
        for item in cart_items:
            if item["product_id"] == product_id and item["weight"] == weight:
                item["quantity"] += 1
                break
        else:
            cart_items.append(
                {
                    "product_id": product_id,
                    "name": name,
                    "weight": weight,
                    "price": price,
                    "quantity": 1,
                }
            )
        session["cart"] = cart_items
        flash("Added to cart", "success")
        # After adding, take user to cart with a flag for popup
        return redirect(url_for("cart", added="1"))

    @app.route("/remove_from_cart", methods=["POST"])
    def remove_from_cart():
        product_id = int(request.form.get("product_id"))
        weight = request.form.get("weight")
        cart_items = session.get("cart", [])
        cart_items = [
            item
            for item in cart_items
            if not (item["product_id"] == product_id and item["weight"] == weight)
        ]
        session["cart"] = cart_items
        flash("Item removed from cart", "info")
        return redirect(url_for("cart"))

    @app.route("/cancel_order", methods=["POST"])
    def cancel_order():
        session.pop("cart", None)
        flash("Order cancelled and cart cleared", "info")
        return redirect(url_for("products"))

    @app.route("/checkout", methods=["GET", "POST"])
    def checkout():
        cart_items = session.get("cart", [])
        if not cart_items:
            flash("Your cart is empty.", "warning")
            return redirect(url_for("products"))

        total = sum(item["price"] * item["quantity"] for item in cart_items)

        if request.method == "POST":
            full_name = request.form.get("full_name")
            phone = request.form.get("phone")
            address = request.form.get("address")
            payment_method = request.form.get("payment_method")

            conn = get_db_connection()
            order_id = None
            if conn:
                cursor = conn.cursor()
                try:
                    user_id = session.get("user_id")
                    cursor.execute(
                        """
                        INSERT INTO orders
                        (user_id, customer_name, phone, address, payment_method, total_amount)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (
                            user_id,
                            full_name,
                            phone,
                            address,
                            payment_method,
                            total,
                        ),
                    )
                    order_id = cursor.lastrowid

                    for item in cart_items:
                        cursor.execute(
                            """
                            INSERT INTO order_items
                            (order_id, product_id, weight, quantity, price)
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (
                                order_id,
                                item["product_id"],
                                item["weight"],
                                item["quantity"],
                                item["price"],
                            ),
                        )

                    conn.commit()
                except Error as e:
                    print(f"Error saving order: {e}")
                    conn.rollback()
                finally:
                    cursor.close()
                    conn.close()

            session.pop("cart", None)
            return render_template(
                "order_confirmation.html",
                order_id=order_id,
                full_name=full_name,
                total=total,
                payment_method=payment_method,
            )

        return render_template(
            "checkout.html", cart_items=cart_items, total=total
        )

    # ---------- Auth ----------

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            name = request.form.get("name")
            email = request.form.get("email")
            password = request.form.get("password")
            confirm_password = request.form.get("confirm_password")

            if not password or len(password) < 6:
                flash("Password must be at least 6 characters.", "danger")
                return redirect(url_for("register"))
            if password != confirm_password:
                flash("Passwords do not match.", "danger")
                return redirect(url_for("register"))

            password_hash = generate_password_hash(password)

            conn = get_db_connection()
            if not conn:
                flash("Database unavailable, please try later.", "danger")
                return redirect(url_for("register"))

            cursor = conn.cursor()
            try:
                cursor.execute(
                    """
                    INSERT INTO users (name, email, password_hash)
                    VALUES (%s, %s, %s)
                    """,
                    (name, email, password_hash),
                )
                conn.commit()
                flash("Registration successful. Please login.", "success")
                return redirect(url_for("login"))
            except Error as e:
                print(f"Error registering user: {e}")
                flash("Email already registered or error occurred.", "danger")
                conn.rollback()
            finally:
                cursor.close()
                conn.close()

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email")
            password = request.form.get("password")

            conn = get_db_connection()
            if not conn:
                flash("Database unavailable, please try later.", "danger")
                return redirect(url_for("login"))

            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT * FROM users WHERE email = %s", (email,)
                )
                user = cursor.fetchone()
                if user and check_password_hash(
                    user["password_hash"], password
                ):
                    session["user_id"] = user["id"]
                    session["user_name"] = user["name"]
                    session["is_admin"] = bool(user.get("is_admin"))
                    flash("Logged in successfully.", "success")
                    return redirect(url_for("home"))
                else:
                    flash("Invalid email or password.", "danger")
            finally:
                cursor.close()
                conn.close()

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("Logged out.", "info")
        return redirect(url_for("home"))

    # ---------- Admin ----------

    def admin_required():
        if not session.get("is_admin"):
            flash("Admin access required.", "danger")
            return False
        return True

    @app.route("/admin")
    def admin_dashboard():
        if not admin_required():
            return redirect(url_for("login"))

        conn = get_db_connection()
        products = []
        orders = []
        if conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute("SELECT * FROM products ORDER BY name ASC")
                products = cursor.fetchall()
                cursor.execute(
                    "SELECT * FROM orders ORDER BY created_at DESC LIMIT 20"
                )
                orders = cursor.fetchall()
            finally:
                cursor.close()
                conn.close()

        return render_template(
            "admin_dashboard.html",
            products=products,
            orders=orders,
        )

    @app.route("/admin/product/add", methods=["POST"])
    def admin_add_product():
        if not admin_required():
            return redirect(url_for("login"))

        name = request.form.get("name")
        slug = request.form.get("slug")
        base_price = request.form.get("base_price")

        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO products (name, slug, base_price) VALUES (%s, %s, %s)",
                    (name, slug, base_price),
                )
                conn.commit()
                flash("Product added.", "success")
            except Error as e:
                print(f"Error adding product: {e}")
                conn.rollback()
                flash("Error adding product.", "danger")
            finally:
                cursor.close()
                conn.close()

        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/product/<int:product_id>/price", methods=["POST"])
    def admin_edit_price(product_id):
        if not admin_required():
            return redirect(url_for("login"))

        base_price = request.form.get("base_price")

        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "UPDATE products SET base_price = %s WHERE id = %s",
                    (base_price, product_id),
                )
                conn.commit()
                flash("Price updated.", "success")
            except Error as e:
                print(f"Error updating price: {e}")
                conn.rollback()
                flash("Error updating price.", "danger")
            finally:
                cursor.close()
                conn.close()

        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/order/<int:order_id>/cancel", methods=["POST"])
    def admin_cancel_order(order_id):
        if not admin_required():
            return redirect(url_for("login"))

        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "UPDATE orders SET status = 'Cancelled' WHERE id = %s",
                    (order_id,),
                )
                conn.commit()
                flash("Order cancelled.", "info")
            except Error as e:
                print(f"Error cancelling order: {e}")
                conn.rollback()
                flash("Error cancelling order.", "danger")
            finally:
                cursor.close()
                conn.close()

        return redirect(url_for("admin_dashboard"))

    # ---------- Contact & WhatsApp ----------

    @app.route("/contact")
    def contact():
        return render_template("contact.html")

    @app.route("/api/cart/summary")
    def cart_summary():
        cart_items = session.get("cart", [])
        return jsonify(cart_items)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)

