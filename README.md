# 🌍 Earthquake Tracker

A real-time earthquake monitoring web application built with **Flask** and **MySQL**, powered by live data from the [USGS Earthquake Feed](https://earthquake.usgs.gov/).

---

## 📌 Features

- 🔐 **User Authentication** — Register, login, and logout with hashed passwords
- 🌐 **Live USGS Data Sync** — Fetches real-time earthquake data on every dashboard load
- 📊 **Dashboard & Stats** — View the latest 100 earthquakes with magnitude, depth, location
- 🔖 **Bookmark Earthquakes** — Save and manage earthquakes of interest
- 🚨 **Custom Alert Filters** — Set magnitude thresholds and location keywords for alerts
- ⚡ **Auto Alerts** — Automatic alerts triggered for earthquakes with magnitude > 6.5 (via MySQL trigger)
- 📍 **Nearest Fault Line** — Haversine-based calculation to find the closest fault line for any earthquake
- 🗂️ **Activity Log** — Tracks user actions (login, logout, bookmarks, filters)

---

## 🛠️ Tech Stack

| Layer     | Technology                    |
|-----------|-------------------------------|
| Backend   | Python 3, Flask               |
| Database  | MySQL                         |
| Frontend  | HTML, CSS, JavaScript (Jinja2)|
| Data API  | USGS GeoJSON Earthquake Feed  |
| Auth      | Werkzeug password hashing     |

---

## 🗄️ Database Schema

7 tables with foreign key relationships and a MySQL trigger:

- `Users` — stores registered users with roles (admin/user)
- `earthquakes` — stores synced USGS earthquake records
- `Saved_Earthquakes` — many-to-many: users ↔ earthquakes
- `Alert_Filters` — per-user magnitude/location alert rules
- `User_Activity_Log` — audit trail of user actions
- `Auto_Alerts` — auto-generated alerts for high-magnitude events
- `Fault_Lines` — seeded fault line coordinates for proximity queries

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.8+
- MySQL Server

### 1. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/earthquake-tracker.git
cd earthquake-tracker
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure the Database
Run the SQL setup script in your MySQL client:
```bash
mysql -u root -p < db_setup.sql
```

### 4. Update Database Credentials
Open `app.py` and update the `db_config` section:
```python
db_config = {
    'host':     'localhost',
    'user':     'your_mysql_user',
    'password': 'your_mysql_password',
    'database': 'earthquake_db'
}
```

### 5. Run the App
```bash
python app.py
```
Visit `http://localhost:5000` in your browser.

---

## 📁 Project Structure

```
earthquake-tracker/
├── app.py               # Main Flask application & API routes
├── db_setup.sql         # Full database schema + seed data
├── requirements.txt     # Python dependencies
└── templates/
    ├── login.html       # Login & registration page
    └── dashboard.html   # Main dashboard UI
```

---

## 🔌 API Endpoints

| Method | Endpoint                          | Description                    |
|--------|-----------------------------------|--------------------------------|
| POST   | `/api/register`                   | Register a new user            |
| POST   | `/api/login`                      | Login                          |
| POST   | `/api/logout`                     | Logout                         |
| POST   | `/api/sync`                       | Manually trigger data sync     |
| GET    | `/api/stats`                      | Get earthquake data & stats    |
| POST   | `/api/save_earthquake`            | Bookmark an earthquake         |
| POST   | `/api/unsave_earthquake`          | Remove bookmark                |
| GET    | `/api/saved_earthquakes`          | Get user's saved earthquakes   |
| GET    | `/api/alert_filters`              | Get user's alert filters       |
| POST   | `/api/alert_filters`              | Add a new alert filter         |
| DELETE | `/api/alert_filters/<id>`         | Delete an alert filter         |
| GET    | `/api/activity_log`               | Get user activity log          |
| GET    | `/api/auto_alerts`                | Get system auto-alerts         |
| GET    | `/api/nearest_fault/<eq_id>`      | Find nearest fault line        |

---

## 🔒 Security Notes

> ⚠️ Before deploying to production:
> - Change `app.secret_key` to a strong random value
> - Move DB credentials to environment variables (use `python-dotenv`)
> - Disable `debug=True` in `app.run()`

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).
