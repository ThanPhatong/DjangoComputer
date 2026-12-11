NEXUS TECH - COMPUTER SHOP (DJANGO)
====================================

This is your upgraded Computer Shop website. It keeps your existing products,
product photos, database, Django admin and product detail pages, and adds:

- Modern responsive online-store design
- Product search, category filters and price sorting
- Product detail gallery
- Session-based shopping cart
- Quantity updates and remove-from-cart
- Checkout form that records a Customer, Order and OrderItem
- Stock validation and stock reduction when an order is placed
- Order confirmation page

RUN ON WINDOWS (VS CODE / POWERSHELL)
-------------------------------------

1. Extract this ZIP file.
2. Open the extracted MyProject_ComputerShop folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:

   py -m venv venv

5. Activate it:

   .\venv\Scripts\Activate.ps1

   If PowerShell blocks activation, run this once in that terminal:

   Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned

   Then activate again.

6. Install the packages:

   python -m pip install -r requirements.txt

7. Apply database migrations:

   python manage.py migrate

8. Start the website:

   python manage.py runserver

9. Open this address in your browser:

   http://127.0.0.1:8000/

ADMIN
-----

Open http://127.0.0.1:8000/admin/

If you do not already have an admin login, create one:

   python manage.py createsuperuser

Use the admin page to add/edit products, categories, brands and product photos.
Your original db.sqlite3 and media/product photos are included.

IMPORTANT
---------

Checkout currently records an order in the local Django database. It does NOT
charge a credit card or connect to a payment provider. Arrange payment and
delivery with the customer separately, or integrate a real payment gateway
before accepting online payments.

For public production hosting, configure a secure SECRET_KEY, DEBUG=False,
ALLOWED_HOSTS, HTTPS, static/media hosting and database backups.
