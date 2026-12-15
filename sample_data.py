
import bcrypt
from db import get_connection


def hash_pw(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


PW = hash_pw("password123")

conn = get_connection()
cur = conn.cursor()

cur.executemany(
    "insert into admin (name, email, password_hash, access_level) VALUES (%s, %s, %s, %s)",
    [
        ("Rumki Hossain", "rumki.admin@gmail.com", PW, "super"),
        ("Rishti islam",    "rishti.admin@gmail.com",  PW, "moderator"),
    ],
)


cur.executemany(
    """insert into users (name, email, phone, password_hash, gender, date_of_birth, location, bio)
       values (%s, %s, %s, %s, %s, %s, %s, %s)""",
    [
        ("Sumaiya Uddin",  "sumaiya@mail.com",  "01711000001", PW, "female",   "2000-03-14", "Dhaka", "Loves movies and street food."),
        ("Tasfia Jahan", "tasfia@mail.com", "01711000002", PW, "female", "2001-07-22", "Dhaka", "Weekend walker, movie fan."),
        ("Mehnaz Ahmed", "mehnaz@mail.com", "01711000003", PW, "female",   "1999-11-05", "Dhaka", "Foodie and concert lover."),
        ("Ayesha Siddika","ayesha@mail.com","01711000004", PW, "female", "2000-01-30", "Dhaka", "Always up for a new restaurant."),
        ("Jannat Hasan",  "Jannat@mail.com",  "01711000005", PW, "female",   "1998-09-18", "Dhaka", "Early morning walker."),
        ("Sadia Rahman", "sadia@mail.com",  "01711000006", PW, "female", "2002-05-09", "Dhaka", "Shopping buddy wanted."),
    ],
)


cur.executemany(
    "insert into activity (name, description) values (%s, %s)",
    [
        ("Movie",      "Watch a film at a cinema"),
        ("Restaurant", "Have a meal together"),
        ("Walking",    "Walk in a park or lakeside"),
        ("Shopping",   "Go shopping together"),
        ("Concert",    "Attend a live music event"),
        ("Book Fair",  "Visit a book fair"),
    ],
)


cur.executemany(
    """insert into venue (name, venue_type, address, city, is_partner, discount_pct)
       values (%s, %s, %s, %s, %s, %s)""",
    [
        ("Star Cineplex",    "cinema",     "Bashundhara City, Panthapath", "Dhaka", True,  20),
        ("Cafe Mango",       "restaurant", "Road 27, Dhanmondi",           "Dhaka", True,  15),
        ("Spicy Table",      "restaurant", "Gulshan Avenue",               "Dhaka", True,  10),
        ("Ramna Park",       "park",       "Ramna, Shahbag",               "Dhaka", False, 0),
        ("Dhanmondi Lake",   "park",       "Road 8A, Dhanmondi",           "Dhaka", False, 0),
        ("Burger Hub",       "restaurant", "Mirpur 10",                    "Dhaka", False, 0),
    ],
)


cur.executemany(
    """insert into verification
         (user_id, verified_by, nid_number, status, reviewed_at)
       values (%s, %s, %s, %s, %s)""",
    [
        (1, 1,    "1990123456781", "approved", "2026-11-01 10:00:00"),
        (2, 1,    "1990123456782", "approved", "2026-11-01 10:30:00"),
        (3, 2,    "1990123456783", "approved", "2026-11-02 09:15:00"),
        (4, 2,    "1990123456784", "approved", "2026-11-02 09:45:00"),
        (5, None, "1990123456785", "pending",  None),
        (6, 1,    "1990123456786", "rejected", "2026-11-03 11:00:00"),
    ],
)


cur.executemany(
    "insert into user_activity (user_id, activity_id) VALUES (%s, %s)",
    [
        (1, 1), (1, 2),          
        (2, 1), (2, 3),          
        (3, 2), (3, 5),          
        (4, 1), (4, 2),         
        (5, 3),                 
        (6, 4),                  
    ],
)


cur.executemany(
    "insert into availability (user_id, avail_date, start_time, end_time) values (%s, %s, %s, %s)",
    [
        (1, "2026-12-20", "16:00", "21:00"),
        (2, "2026-12-20", "17:00", "22:00"),   
        (3, "2026-12-22", "18:00", "22:00"),
        (4, "2026-12-22", "19:00", "23:00"),   
        (4, "2026-12-20", "15:00", "18:00"),   
        (5, "2026-12-21", "06:00", "08:00"),
    ],
)


cur.executemany(
    """insert into matches
         (requester_id, receiver_id, activity_id, match_date, match_time, status)
       values (%s, %s, %s, %s, %s, %s)""",
    [
        (1, 2, 1, "2026-12-05", "18:00", "completed"),  # Rahim -> Nusrat, Movie
        (3, 4, 2, "2026-12-22", "20:00", "accepted"),   # Tanvir -> Ayesha, Restaurant
        (1, 4, 1, "2026-12-20", "17:30", "pending"),    # Rahim -> Ayesha, Movie
    ],
)

# ---------- booking ----------
cur.executemany(
    """insert into booking
         (match_id, venue_id, custom_place, booking_date, booking_time, is_discounted, status)
       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
    [
        (1, 1,    None,                 "2026-12-05", "18:00", True,  "completed"),  # partner cinema, discount
        (2, None, "Local Tea Garden",   "2026-12-22", "20:00", False, "requested"),  # non-partner, no discount
    ],
)

conn.commit()
cur.close()
conn.close()
print("Sample data inserted.")