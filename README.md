# EventHub - Event Registration System

## Project Overview
EventHub is a web-based Event Registration System developed using Flask and SQLite. It allows users to register, log in, browse events, register for events, and view their registered events. An admin can manage events through a dedicated dashboard.

## Features

### User Module
- User Registration
- User Login & Logout
- View Available Events
- Register for Events
- View My Registered Events

### Admin Module
- Admin Login
- Admin Dashboard
- Add New Events
- View Event Applicants

## Technologies Used
- Python
- Flask
- SQLite
- HTML5
- CSS3
- Jinja2
- Git
- GitHub

## Project Structure

```
EventHub/
│── app.py
│── database.db
│── requirements.txt
│── README.md
│── .gitignore
│
├── templates/
├── static/
```

## Installation

1. Clone the repository:
```
git clone https://github.com/YOUR_USERNAME/eventhub-event-registration-system.git
```

2. Open the project folder:
```
cd eventhub-event-registration-system
```

3. Install dependencies:
```
pip install -r requirements.txt
```

4. Run the project:
```
python app.py
```

5. Open your browser and visit:
```
http://127.0.0.1:5000
```

## Future Enhancements
- Email Notifications
- QR Code Event Check-in
- Search & Filter Events
- Online Payments
- PostgreSQL Database
- Mobile Application