# Bomet University Kipsigis Students Association Flask App

A premium Flask website package for:
- student registration
- admin login
- member records management
- Excel export
- public announcements
- event gallery uploads

## Main features
- Member registration form
- Duplicate registration number prevention
- Secure admin login
- Admin dashboard with search and year filter
- Publish announcements to all website visitors
- Upload and manage gallery photos
- Download members list in Excel format
- Delete members, announcements, and photos
- Premium green, white, and blue design

## Default admin login
- Username: `admin`
- Password: `admin123`

Change these in production using environment variables:
- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`
- `SECRET_KEY`

## Run locally
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open:
- Home: `http://127.0.0.1:5000`
- Admin: `http://127.0.0.1:5000/admin/login`

## Deploy
This package is ready for Render or any Flask host.

## Important note about bulk messaging
This package includes a real admin announcement system that publishes messages to all members through the website.

If you want real SMS or WhatsApp delivery to every phone number, that requires a third-party gateway such as:
- Africa's Talking
- Twilio
- WhatsApp Business API

That integration is not included in this package yet because it needs your own API keys and billing setup.
