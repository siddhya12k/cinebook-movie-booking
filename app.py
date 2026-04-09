from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from mysql.connector import Error
from functools import wraps
from datetime import datetime
import hashlib
import os
import pandas as pd
from flask import send_file
import io

app = Flask(__name__)
app.secret_key = os.urandom(24)

# ─── DB CONFIG ────────────────────────────────────────────────────────────────
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root123',          # <-- change to your MySQL password
    'database': 'cinebook_db'
}

def get_db():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"DB Error: {e}")
        return None

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ─── AUTH DECORATORS ─────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated

# ─── ROUTES: AUTH ─────────────────────────────────────────────────────────────
@app.route('/')
def index():
    db = get_db()
    movies = []
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT * FROM movies WHERE is_active = 1 ORDER BY release_date DESC LIMIT 8")
        movies = cur.fetchall()
        db.close()
    return render_template('index.html', movies=movies)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name     = request.form['name'].strip()
        email    = request.form['email'].strip().lower()
        phone    = request.form['phone'].strip()
        password = request.form['password']

        if not all([name, email, phone, password]):
            flash('All fields are required.', 'danger')
            return redirect(url_for('register'))

        db = get_db()
        if db:
            cur = db.cursor(dictionary=True)
            cur.execute("SELECT user_id FROM users WHERE email = %s", (email,))
            if cur.fetchone():
                flash('Email already registered.', 'danger')
                db.close()
                return redirect(url_for('register'))

            cur.execute(
                "INSERT INTO users (name, email, phone, password_hash, role) VALUES (%s,%s,%s,%s,'user')",
                (name, email, phone, hash_password(password))
            )
            db.commit()
            db.close()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        email    = request.form['email'].strip().lower()
        password = request.form['password']

        db = get_db()
        if db:
            cur = db.cursor(dictionary=True)
            cur.execute("SELECT * FROM users WHERE email = %s AND password_hash = %s",
                        (email, hash_password(password)))
            user = cur.fetchone()
            db.close()
            if user:
                session['user_id'] = user['user_id']
                session['name']    = user['name']
                session['role']    = user['role']
                flash(f"Welcome back, {user['name']}!", 'success')
                return redirect(url_for('admin_dashboard') if user['role'] == 'admin' else url_for('index'))
            else:
                flash('Invalid email or password.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

# ─── ROUTES: MOVIES ──────────────────────────────────────────────────────────
@app.route('/movies')
def movies():
    db = get_db()
    genre  = request.args.get('genre', '')
    search = request.args.get('search', '').strip()
    movie_list = []
    genres = []

    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT DISTINCT genre FROM movies WHERE is_active=1 ORDER BY genre")
        genres = [row['genre'] for row in cur.fetchall()]

        query  = "SELECT * FROM movies WHERE is_active=1"
        params = []
        if genre:
            query += " AND genre = %s"
            params.append(genre)
        if search:
            query += " AND (title LIKE %s OR description LIKE %s)"
            params += [f'%{search}%', f'%{search}%']
        query += " ORDER BY release_date DESC"
        cur.execute(query, params)
        movie_list = cur.fetchall()
        db.close()

    return render_template('movies.html', movies=movie_list, genres=genres,
                           selected_genre=genre, search=search)

@app.route('/movie/<int:movie_id>')
def movie_detail(movie_id):
    db = get_db()
    movie  = None
    shows  = []
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT * FROM movies WHERE movie_id = %s", (movie_id,))
        movie = cur.fetchone()
        if movie:
            cur.execute("""
                SELECT 
                    s.show_id,
                    s.movie_id,
                    s.screen_id,
                    s.show_date,
                    s.show_time,
                    s.ticket_price,
                    m.title,
                    m.poster_url,
                    m.duration_min,
                    m.genre,
                    sc.name AS screen_name,
                    sc.total_seats,
                    sc.seat_rows,
                    sc.`cols`
                FROM shows s
                JOIN movies m ON s.movie_id = m.movie_id
                JOIN screens sc ON s.screen_id = sc.screen_id
                WHERE s.show_id = %s
            """, (movie_id,))
            shows = cur.fetchall()

            from datetime import datetime

            for show in shows:
                if show['show_time']:
                    show['show_time'] = (datetime.min + show['show_time']).strftime('%I:%M %p')
            
        db.close()
    if not movie:
        flash('Movie not found.', 'danger')
        return redirect(url_for('movies'))
    return render_template('movie_detail.html', movie=movie, shows=shows)

# ─── ROUTES: SEAT SELECTION & BOOKING ────────────────────────────────────────
@app.route('/select-seats/<int:show_id>')
@login_required
def select_seats(show_id):
    db = get_db()
    show   = None
    booked = []
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("""
            SELECT s.*, m.title, m.poster_url, m.duration_min, m.genre,
                   sc.name AS screen_name, sc.total_seats, sc.seat_rows AS seat_rows, sc.`cols`
            FROM shows s
            JOIN movies m  ON s.movie_id  = m.movie_id
            JOIN screens sc ON s.screen_id = sc.screen_id
            WHERE s.show_id = %s
        """, (show_id,))
        show = cur.fetchone()
        if show:
            cur.execute("""
                SELECT bd.seat_label
                FROM booking_details bd
                JOIN bookings b ON bd.booking_id = b.booking_id
                WHERE b.show_id = %s AND b.status != 'cancelled'
            """, (show_id,))
            booked = [r['seat_label'] for r in cur.fetchall()]
        db.close()

    if not show:
        flash('Show not found.', 'danger')
        return redirect(url_for('movies'))

    return render_template('select_seats.html', show=show, booked_seats=booked)

@app.route('/confirm-booking', methods=['POST'])
@login_required
def confirm_booking():
    show_id   = int(request.form['show_id'])
    seats_raw = request.form.get('seats', '')
    seats     = [s.strip() for s in seats_raw.split(',') if s.strip()]

    if not seats:
        flash('Please select at least one seat.', 'warning')
        return redirect(url_for('select_seats', show_id=show_id))

    db = get_db()
    booking_id = None
    if db:
        cur = db.cursor(dictionary=True)
        # Verify seats not already booked
        placeholders = ','.join(['%s'] * len(seats))
        cur.execute(f"""
            SELECT bd.seat_label FROM booking_details bd
            JOIN bookings b ON bd.booking_id = b.booking_id
            WHERE b.show_id = %s AND b.status != 'cancelled'
            AND bd.seat_label IN ({placeholders})
        """, [show_id] + seats)
        conflict = cur.fetchall()
        if conflict:
            taken = ', '.join([r['seat_label'] for r in conflict])
            flash(f'Seats already booked: {taken}. Please re-select.', 'danger')
            db.close()
            return redirect(url_for('select_seats', show_id=show_id))

        cur.execute("SELECT ticket_price FROM shows WHERE show_id = %s", (show_id,))
        show = cur.fetchone()
        total = show['ticket_price'] * len(seats)

        cur.execute("""
            INSERT INTO bookings (user_id, show_id, total_amount, status, booked_at)
            VALUES (%s, %s, %s, 'confirmed', NOW())
        """, (session['user_id'], show_id, total))
        booking_id = cur.lastrowid

        for seat in seats:
            cur.execute(
                "INSERT INTO booking_details (booking_id, seat_label) VALUES (%s,%s)",
                (booking_id, seat)
            )
        db.commit()
        db.close()

    flash('Booking confirmed! 🎉', 'success')
    return redirect(url_for('booking_confirmation', booking_id=booking_id))

@app.route('/booking/<int:booking_id>')
@login_required
def booking_confirmation(booking_id):
    db = get_db()
    booking = None
    seats   = []
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("""
            SELECT b.*, u.name AS user_name, u.email,
                   m.title, m.poster_url, m.genre,
                   s.show_date, s.show_time, s.ticket_price,
                   sc.name AS screen_name
            FROM bookings b
            JOIN users u   ON b.user_id   = u.user_id
            JOIN shows s   ON b.show_id   = s.show_id
            JOIN movies m  ON s.movie_id  = m.movie_id
            JOIN screens sc ON s.screen_id = sc.screen_id
            WHERE b.booking_id = %s AND b.user_id = %s
        """, (booking_id, session['user_id']))
        booking = cur.fetchone()
        if booking:
            cur.execute("SELECT seat_label FROM booking_details WHERE booking_id = %s", (booking_id,))
            seats = [r['seat_label'] for r in cur.fetchall()]
        db.close()

    if not booking:
        flash('Booking not found.', 'danger')
        return redirect(url_for('my_bookings'))

    return render_template('booking_confirmation.html', booking=booking, seats=seats)

# ─── ROUTES: USER HISTORY ─────────────────────────────────────────────────────
@app.route('/my-bookings')
@login_required
def my_bookings():
    db = get_db()
    bookings = []
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("""
            SELECT b.booking_id, b.total_amount, b.status, b.booked_at,
                   m.title, m.poster_url, m.genre,
                   s.show_date, s.show_time,
                   sc.name AS screen_name,
                   GROUP_CONCAT(bd.seat_label ORDER BY bd.seat_label) AS seats
            FROM bookings b
            JOIN shows s   ON b.show_id   = s.show_id
            JOIN movies m  ON s.movie_id  = m.movie_id
            JOIN screens sc ON s.screen_id = sc.screen_id
            JOIN booking_details bd ON b.booking_id = bd.booking_id
            WHERE b.user_id = %s
            GROUP BY b.booking_id
            ORDER BY b.booked_at DESC
        """, (session['user_id'],))
        bookings = cur.fetchall()
        db.close()
    return render_template('my_bookings.html', bookings=bookings)

@app.route('/cancel-booking/<int:booking_id>', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    db = get_db()
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("""
            UPDATE bookings SET status='cancelled'
            WHERE booking_id=%s AND user_id=%s AND status='confirmed'
        """, (booking_id, session['user_id']))
        db.commit()
        db.close()
        flash('Booking cancelled.', 'info')
    return redirect(url_for('my_bookings'))

# ─── ROUTES: ADMIN ────────────────────────────────────────────────────────────
@app.route('/admin')
@admin_required
def admin_dashboard():
    db = get_db()
    stats = {}
    recent_bookings = []
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT COUNT(*) AS c FROM users WHERE role='user'")
        stats['users'] = cur.fetchone()['c']
        cur.execute("SELECT COUNT(*) AS c FROM movies WHERE is_active=1")
        stats['movies'] = cur.fetchone()['c']
        cur.execute("SELECT COUNT(*) AS c FROM bookings WHERE status='confirmed'")
        stats['bookings'] = cur.fetchone()['c']
        cur.execute("SELECT COALESCE(SUM(total_amount),0) AS rev FROM bookings WHERE status='confirmed'")
        stats['revenue'] = cur.fetchone()['rev']

        cur.execute("""
            SELECT b.booking_id, u.name AS user_name, m.title,
                   b.total_amount, b.status, b.booked_at,
                   GROUP_CONCAT(bd.seat_label) AS seats
            FROM bookings b
            JOIN users u ON b.user_id = u.user_id
            JOIN shows s ON b.show_id = s.show_id
            JOIN movies m ON s.movie_id = m.movie_id
            JOIN booking_details bd ON b.booking_id = bd.booking_id
            GROUP BY b.booking_id
            ORDER BY b.booked_at DESC LIMIT 10
        """)
        recent_bookings = cur.fetchall()
        db.close()
    return render_template('admin/dashboard.html', stats=stats, recent_bookings=recent_bookings)

@app.route('/admin/movies')
@admin_required
def admin_movies():
    db = get_db()
    movies = []
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT * FROM movies ORDER BY created_at DESC")
        movies = cur.fetchall()
        db.close()
    return render_template('admin/movies.html', movies=movies)

@app.route('/admin/movies/add', methods=['GET', 'POST'])
@admin_required
def admin_add_movie():
    if request.method == 'POST':
        title        = request.form['title'].strip()
        description  = request.form['description'].strip()
        genre        = request.form['genre'].strip()
        language     = request.form['language'].strip()
        duration_min = request.form['duration_min']
        release_date = request.form['release_date']
        poster_url   = request.form['poster_url'].strip()
        rating       = request.form['rating']

        db = get_db()
        if db:
            cur = db.cursor()
            cur.execute("""
                INSERT INTO movies (title, description, genre, language, duration_min, release_date, poster_url, rating, is_active)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,1)
            """, (title, description, genre, language, duration_min, release_date, poster_url, rating))
            db.commit()
            db.close()
            flash('Movie added successfully.', 'success')
            return redirect(url_for('admin_movies'))

    return render_template('admin/add_movie.html')

@app.route('/admin/movies/edit/<int:movie_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_movie(movie_id):
    db = get_db()
    movie = None
    if db:
        cur = db.cursor(dictionary=True)
        if request.method == 'POST':
            cur.execute("""
                UPDATE movies SET title=%s, description=%s, genre=%s, language=%s,
                duration_min=%s, release_date=%s, poster_url=%s, rating=%s, is_active=%s
                WHERE movie_id=%s
            """, (
                request.form['title'], request.form['description'], request.form['genre'],
                request.form['language'], request.form['duration_min'], request.form['release_date'],
                request.form['poster_url'], request.form['rating'],
                1 if request.form.get('is_active') else 0, movie_id
            ))
            db.commit()
            db.close()
            flash('Movie updated.', 'success')
            return redirect(url_for('admin_movies'))

        cur.execute("SELECT * FROM movies WHERE movie_id=%s", (movie_id,))
        movie = cur.fetchone()
        db.close()

    return render_template('admin/edit_movie.html', movie=movie)

@app.route('/admin/movies/delete/<int:movie_id>', methods=['POST'])
@admin_required
def admin_delete_movie(movie_id):
    db = get_db()
    if db:
        cur = db.cursor()
        cur.execute("UPDATE movies SET is_active=0 WHERE movie_id=%s", (movie_id,))
        db.commit()
        db.close()
        flash('Movie removed.', 'info')
    return redirect(url_for('admin_movies'))

@app.route('/admin/shows')
@admin_required
def admin_shows():
    db = get_db()
    shows = []
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("""
            SELECT s.*, m.title AS movie_title, sc.name AS screen_name
            FROM shows s
            JOIN movies m ON s.movie_id = m.movie_id
            JOIN screens sc ON s.screen_id = sc.screen_id
            ORDER BY s.show_date DESC, s.show_time
        """)
        shows = cur.fetchall()
        db.close()
    return render_template('admin/shows.html', shows=shows)

@app.route('/admin/shows/add', methods=['GET', 'POST'])
@admin_required
def admin_add_show():
    db = get_db()
    movies  = []
    screens = []
    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT movie_id, title FROM movies WHERE is_active=1 ORDER BY title")
        movies = cur.fetchall()
        cur.execute("SELECT screen_id, name FROM screens ORDER BY name")
        screens = cur.fetchall()

        if request.method == 'POST':
            cur2 = db.cursor()
            cur2.execute("""
                INSERT INTO shows (movie_id, screen_id, show_date, show_time, ticket_price)
                VALUES (%s,%s,%s,%s,%s)
            """, (request.form['movie_id'], request.form['screen_id'],
                  request.form['show_date'], request.form['show_time'],
                  request.form['ticket_price']))
            db.commit()
            db.close()
            flash('Show scheduled.', 'success')
            return redirect(url_for('admin_shows'))
        db.close()

    return render_template('admin/add_show.html', movies=movies, screens=screens)

@app.route('/admin/reports')
@admin_required
def admin_reports():
    db = get_db()
    report = []
    genre_filter = request.args.get('genre', '')
    date_from    = request.args.get('date_from', '')
    date_to      = request.args.get('date_to', '')
    genres = []

    if db:
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT DISTINCT genre FROM movies ORDER BY genre")
        genres = [r['genre'] for r in cur.fetchall()]

        query = """
            SELECT m.title, m.genre, s.show_date, sc.name AS screen_name,
                   COUNT(b.booking_id) AS total_bookings,
                   SUM(b.total_amount) AS revenue
            FROM bookings b
            JOIN shows s ON b.show_id = s.show_id
            JOIN movies m ON s.movie_id = m.movie_id
            JOIN screens sc ON s.screen_id = sc.screen_id
            WHERE b.status = 'confirmed'
        """
        params = []
        if genre_filter:
            query += " AND m.genre = %s"; params.append(genre_filter)
        if date_from:
            query += " AND s.show_date >= %s"; params.append(date_from)
        if date_to:
            query += " AND s.show_date <= %s"; params.append(date_to)
        query += " GROUP BY m.movie_id, s.show_id ORDER BY s.show_date DESC"
        cur.execute(query, params)
        report = cur.fetchall()
        db.close()

    return render_template('admin/reports.html', report=report, genres=genres,
                           genre_filter=genre_filter, date_from=date_from, date_to=date_to)

@app.route('/admin/reports/export')
@admin_required
def admin_reports_export():
    db = get_db()
    report = []
    genre_filter = request.args.get('genre', '')
    date_from    = request.args.get('date_from', '')
    date_to      = request.args.get('date_to', '')

    if db:
        cur = db.cursor(dictionary=True)

        query = """
            SELECT m.title, m.genre, s.show_date, sc.name AS screen_name,
                   COUNT(b.booking_id) AS total_bookings,
                   SUM(b.total_amount) AS revenue
            FROM bookings b
            JOIN shows s ON b.show_id = s.show_id
            JOIN movies m ON s.movie_id = m.movie_id
            JOIN screens sc ON s.screen_id = sc.screen_id
            WHERE b.status = 'confirmed'
        """
        params = []

        if genre_filter:
            query += " AND m.genre = %s"
            params.append(genre_filter)

        if date_from:
            query += " AND s.show_date >= %s"
            params.append(date_from)

        if date_to:
            query += " AND s.show_date <= %s"
            params.append(date_to)

        query += " GROUP BY m.movie_id, s.show_id ORDER BY s.show_date DESC"

        cur.execute(query, params)
        report = cur.fetchall()
        db.close()

    # Convert to DataFrame
    df = pd.DataFrame(report)

    # Handle empty data safely
    if df.empty:
        df = pd.DataFrame(columns=[
            "title", "genre", "show_date", "screen_name",
            "total_bookings", "revenue"
        ])

    # Create Excel file in memory
    output = io.BytesIO()
    df.to_excel(output, index=False, engine='openpyxl')
    output.seek(0)

    return send_file(
        output,
        download_name="booking_report.xlsx",
        as_attachment=True,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

if __name__ == '__main__':
    app.run(debug=True)