-- ============================================================
-- CineBook DB Schema — MIT-WPU MCA Open Source Project
-- Run this file in MySQL before starting the app
-- ============================================================

CREATE DATABASE IF NOT EXISTS cinebook_db;

USE cinebook_db;

-- TABLE 1: users
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(15) NOT NULL,
    password_hash VARCHAR(64) NOT NULL,
    role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE = InnoDB;

-- TABLE 2: movies
CREATE TABLE IF NOT EXISTS movies (
    movie_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    genre VARCHAR(50) NOT NULL,
    language VARCHAR(50) NOT NULL DEFAULT 'English',
    duration_min INT NOT NULL,
    release_date DATE NOT NULL,
    poster_url VARCHAR(500),
    rating DECIMAL(3, 1) DEFAULT 0.0,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE = InnoDB;

-- TABLE 3: screens
CREATE TABLE IF NOT EXISTS screens (
    screen_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    total_seats INT NOT NULL DEFAULT 80,
    seat_rows INT NOT NULL DEFAULT 10,
    cols INT NOT NULL DEFAULT 10
) ENGINE = InnoDB;

-- TABLE 4: shows
CREATE TABLE IF NOT EXISTS shows (
    show_id INT AUTO_INCREMENT PRIMARY KEY,
    movie_id INT NOT NULL,
    screen_id INT NOT NULL,
    show_date DATE NOT NULL,
    show_time TIME NOT NULL,
    ticket_price DECIMAL(8, 2) NOT NULL,
    FOREIGN KEY (movie_id) REFERENCES movies (movie_id) ON DELETE CASCADE,
    FOREIGN KEY (screen_id) REFERENCES screens (screen_id) ON DELETE CASCADE,
    UNIQUE KEY unique_show (
        screen_id,
        show_date,
        show_time
    )
) ENGINE = InnoDB;

-- TABLE 5: bookings
CREATE TABLE IF NOT EXISTS bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    show_id INT NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    status ENUM('confirmed', 'cancelled') NOT NULL DEFAULT 'confirmed',
    booked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE,
    FOREIGN KEY (show_id) REFERENCES shows (show_id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- TABLE 6: booking_details (seat-level breakdown)
CREATE TABLE IF NOT EXISTS booking_details (
    detail_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    seat_label VARCHAR(10) NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings (booking_id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- ─── SEED DATA ──────────────────────────────────────────────────────────────

-- Admin user (password: admin123)
INSERT INTO
    users (
        name,
        email,
        phone,
        password_hash,
        role
    )
VALUES (
        'Admin',
        'admin@cinebook.com',
        '9999999999',
        SHA2('admin123', 256),
        'admin'
    );

-- Demo user (password: user123)
INSERT INTO
    users (
        name,
        email,
        phone,
        password_hash,
        role
    )
VALUES (
        'Priya Sharma',
        'priya@example.com',
        '9876543210',
        SHA2('user123', 256),
        'user'
    );

-- Screens
INSERT INTO
    screens (
        name,
        total_seats,
        seat_rows,
        cols
    )
VALUES ('Screen 1 – Gold', 80, 8, 10),
    (
        'Screen 2 – Silver',
        60,
        6,
        10
    ),
    (
        'Screen 3 – Platinum',
        40,
        4,
        10
    );

-- Movies
INSERT INTO
    movies (
        title,
        description,
        genre,
        language,
        duration_min,
        release_date,
        poster_url,
        rating
    )
VALUES (
        'Kalki 2898 AD',
        'A mythological science-fiction epic set in the distant future where ancient prophecies collide with advanced technology.',
        'Sci-Fi',
        'Hindi',
        180,
        '2024-06-27',
        'https://upload.wikimedia.org/wikipedia/en/thumb/8/84/Kalki_2898_-_AD_film_poster.jpg/220px-Kalki_2898_-_AD_film_poster.jpg',
        7.8
    ),
    (
        'Stree 2',
        'The spirit returns, but this time the men of Chanderi must face an even bigger supernatural threat.',
        'Horror-Comedy',
        'Hindi',
        150,
        '2024-08-15',
        'https://upload.wikimedia.org/wikipedia/en/thumb/3/3c/Stree_2_poster.jpg/220px-Stree_2_poster.jpg',
        8.5
    ),
    (
        'The Dark Knight',
        'Batman faces the Joker, a criminal mastermind who plunges Gotham City into anarchy.',
        'Action',
        'English',
        152,
        '2008-07-18',
        'https://upload.wikimedia.org/wikipedia/en/thumb/1/1c/The_Dark_Knight_%282008_film%29.jpg/220px-The_Dark_Knight_%282008_film%29.jpg',
        9.0
    ),
    (
        'Interstellar',
        'A team of explorers travel through a wormhole in space in an attempt to ensure humanity survival.',
        'Sci-Fi',
        'English',
        169,
        '2014-11-07',
        'https://upload.wikimedia.org/wikipedia/en/thumb/b/bc/Interstellar_film_poster.jpg/220px-Interstellar_film_poster.jpg',
        8.7
    ),
    (
        'Pushpa 2: The Rule',
        'Pushpa Raj expands his smuggling empire while facing a fierce rivalry with a new adversary.',
        'Action',
        'Telugu',
        210,
        '2024-12-05',
        'https://upload.wikimedia.org/wikipedia/en/thumb/5/57/Pushpa_2_-_The_Rule_poster.jpg/220px-Pushpa_2_-_The_Rule_poster.jpg',
        7.9
    ),
    (
        'Dune: Part Two',
        'Paul Atreides unites with Chani and the Fremen while seeking revenge against the conspirators who destroyed his family.',
        'Sci-Fi',
        'English',
        166,
        '2024-03-01',
        'https://upload.wikimedia.org/wikipedia/en/thumb/8/8e/Dune_Part_Two_poster.jpg/220px-Dune_Part_Two_poster.jpg',
        8.5
    ),
    (
        'Animal',
        'A son grows up to be a ruthless man after his father is attacked, and will go to any lengths to protect him.',
        'Drama',
        'Hindi',
        202,
        '2023-12-01',
        'https://upload.wikimedia.org/wikipedia/en/thumb/7/7b/Animal_film_poster.jpg/220px-Animal_film_poster.jpg',
        7.3
    ),
    (
        'Oppenheimer',
        'The story of American scientist J. Robert Oppenheimer and his role in the development of the atomic bomb.',
        'Drama',
        'English',
        180,
        '2023-07-21',
        'https://upload.wikimedia.org/wikipedia/en/thumb/4/4a/Oppenheimer_%28film%29.jpg/220px-Oppenheimer_%28film%29.jpg',
        8.9
    );

-- Shows (next week onwards)
INSERT INTO
    shows (
        movie_id,
        screen_id,
        show_date,
        show_time,
        ticket_price
    )
VALUES (
        1,
        1,
        DATE_ADD(CURDATE(), INTERVAL 1 DAY),
        '10:00:00',
        250.00
    ),
    (
        1,
        2,
        DATE_ADD(CURDATE(), INTERVAL 1 DAY),
        '14:00:00',
        200.00
    ),
    (
        1,
        3,
        DATE_ADD(CURDATE(), INTERVAL 1 DAY),
        '18:30:00',
        300.00
    ),
    (
        2,
        1,
        DATE_ADD(CURDATE(), INTERVAL 1 DAY),
        '11:00:00',
        220.00
    ),
    (
        2,
        2,
        DATE_ADD(CURDATE(), INTERVAL 2 DAY),
        '15:00:00',
        200.00
    ),
    (
        3,
        3,
        DATE_ADD(CURDATE(), INTERVAL 2 DAY),
        '12:00:00',
        180.00
    ),
    (
        4,
        1,
        DATE_ADD(CURDATE(), INTERVAL 2 DAY),
        '16:00:00',
        200.00
    ),
    (
        5,
        2,
        DATE_ADD(CURDATE(), INTERVAL 3 DAY),
        '09:00:00',
        250.00
    ),
    (
        6,
        3,
        DATE_ADD(CURDATE(), INTERVAL 3 DAY),
        '13:00:00',
        280.00
    ),
    (
        7,
        1,
        DATE_ADD(CURDATE(), INTERVAL 4 DAY),
        '17:00:00',
        220.00
    ),
    (
        8,
        2,
        DATE_ADD(CURDATE(), INTERVAL 4 DAY),
        '20:00:00',
        300.00
    );

-- ─── USEFUL QUERIES FOR VIVA ─────────────────────────────────────────────────

-- SELECT with JOIN (bookings report)
-- SELECT u.name, m.title, b.total_amount, b.status, s.show_date
-- FROM bookings b
-- JOIN users u ON b.user_id = u.user_id
-- JOIN shows s ON b.show_id = s.show_id
-- JOIN movies m ON s.movie_id = m.movie_id
-- WHERE b.status = 'confirmed'
-- ORDER BY b.booked_at DESC;

-- Revenue per movie
-- SELECT m.title, COUNT(b.booking_id) AS bookings, SUM(b.total_amount) AS revenue
-- FROM bookings b
-- JOIN shows s ON b.show_id = s.show_id
-- JOIN movies m ON s.movie_id = m.movie_id
-- GROUP BY m.movie_id ORDER BY revenue DESC;