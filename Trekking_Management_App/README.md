# Trekking Management Application

A basic Flask + SQLite project for managing treks, staff, users, and bookings.

## Run in VS Code

1. Open this folder in VS Code.
2. Open Terminal.
3. Create a virtual environment:
   python -m venv venv
4. Activate it on Windows:
   venv\Scripts\activate
5. Install dependencies:
   pip install -r requirements.txt
6. Run:
   python app.py
7. Open:
   http://127.0.0.1:5000

The SQLite database `trekking.db` is created automatically.

## Default Admin
Email: admin@trek.com
Password: admin123

## Main Roles
- Admin: manages treks, approves staff, assigns staff, views bookings/users.
- Trek Staff: registers, waits for approval, views assigned treks, updates trek status.
- User/Trekker: registers, views/searches treks, books treks, sees booking history.

## Project Structure
- app.py: application, routes, and database models
- templates/: HTML/Jinja2 pages
- static/style.css: simple styling
- trekking.db: SQLite database
- api.yaml: basic API definition
