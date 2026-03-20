# 🎬 CineBook — Movie Ticket Booking System
**MIT-WPU MCA Open Source Project | Python · Flask · MySQL · Bootstrap**

---

## Tech Stack
| Layer      | Technology                          |
|------------|-------------------------------------|
| Backend    | Python 3.x · Flask 3.0              |
| Frontend   | HTML5 · CSS3 · Bootstrap 5.3        |
| Database   | MySQL 8.x                           |
| Auth       | Flask Sessions · SHA-256 Hashing    |
| Fonts      | Bebas Neue · DM Sans (Google Fonts) |

---

## Project Structure
```
cinebook/
├── app.py                  # Main Flask application (all routes)
├── schema.sql              # MySQL schema + seed data
├── requirements.txt        # Python dependencies
├── static/
│   └── css/
│       └── style.css       # Global dark-cinema stylesheet
└── templates/
    ├── base.html           # Base layout (navbar, footer, flash)
    ├── index.html          # Homepage with movie grid
    ├── movies.html         # Browse + filter movies
    ├── movie_detail.html   # Movie info + show timings
    ├── select_seats.html   # Interactive seat map
    ├── booking_confirmation.html
    ├── my_bookings.html    # User booking history
    ├── login.html
    ├── register.html
    └── admin/
        ├── base_admin.html
        ├── dashboard.html  # Stats + recent bookings
        ├── movies.html     # CRUD movie listings
        ├── add_movie.html
        ├── edit_movie.html
        ├── shows.html      # Schedule shows
        ├── add_show.html
        └── reports.html    # Filtered revenue reports
```

---

## Setup Instructions

### 1. Create MySQL Database
Open MySQL Workbench or terminal and run:
```sql
source path/to/schema.sql
```
This creates the `cinebook_db` database with all tables and seed data.

### 2. Update DB Password
Open `app.py` and set your MySQL root password:
```python
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'YOUR_PASSWORD_HERE',   # ← change this
    'database': 'cinebook_db'
}
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the App
```bash
python app.py
```
Visit: **http://127.0.0.1:5000**

---

## Demo Login Credentials

| Role  | Email                    | Password  |
|-------|--------------------------|-----------|
| User  | priya@example.com        | user123   |
| Admin | admin@cinebook.com       | admin123  |

---

## Database Tables (6 Normalized Tables)

| Table            | Description                          |
|------------------|--------------------------------------|
| `users`          | Registered users (user / admin role) |
| `movies`         | Movie listings with metadata         |
| `screens`        | Cinema screens with seat layout      |
| `shows`          | Scheduled shows (movie + screen)     |
| `bookings`       | User bookings per show               |
| `booking_details`| Seat-level breakdown per booking     |

---

## Features Implemented

### User Side
- Browse all movies with genre filter + search
- View movie detail with show timings
- Interactive seat map (real-time availability)
- Confirm booking with seat selection
- Digital booking confirmation ticket
- Booking history with cancel option
- User registration + login/logout

### Admin Side
- Dashboard with stats (users, movies, bookings, revenue)
- Add / Edit / Deactivate movies (full CRUD)
- Schedule shows for any screen
- Revenue reports with genre + date range filter

---

## University Requirements Checklist

| Requirement                         | Status |
|-------------------------------------|--------|
| 5+ normalized tables                | ✅ 6 tables |
| INSERT / SELECT / UPDATE / DELETE   | ✅ All implemented |
| JOIN query                          | ✅ Multi-table JOINs in bookings |
| Primary keys + Foreign keys         | ✅ All tables |
| NOT NULL / UNIQUE constraints       | ✅ Applied |
| Dynamic data from DB to frontend    | ✅ All pages |
| Forms that store to DB              | ✅ Register, booking, admin forms |
| Filtered search / report            | ✅ Movie search + admin reports |
| Login + Session handling            | ✅ Flask sessions |
| Role-based access                   | ✅ user / admin roles |
| Open-source stack only              | ✅ Flask, MySQL, Bootstrap |

---

## Sample SQL Queries (for Viva)

```sql
-- 1. All confirmed bookings with JOIN
SELECT u.name, m.title, b.total_amount, s.show_date
FROM bookings b
JOIN users u ON b.user_id = u.user_id
JOIN shows s ON b.show_id = s.show_id
JOIN movies m ON s.movie_id = m.movie_id
WHERE b.status = 'confirmed';

-- 2. Revenue per movie
SELECT m.title, COUNT(b.booking_id) AS bookings, SUM(b.total_amount) AS revenue
FROM bookings b
JOIN shows s ON b.show_id = s.show_id
JOIN movies m ON s.movie_id = m.movie_id
GROUP BY m.movie_id ORDER BY revenue DESC;

-- 3. Seats booked for a show
SELECT bd.seat_label FROM booking_details bd
JOIN bookings b ON bd.booking_id = b.booking_id
WHERE b.show_id = 1 AND b.status = 'confirmed';

-- 4. UPDATE: cancel a booking
UPDATE bookings SET status = 'cancelled' WHERE booking_id = 5;

-- 5. DELETE: remove a booking detail
DELETE FROM booking_details WHERE booking_id = 5;
```
