import bcrypt
from db import get_connection


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


PW = hash_password("password123")

conn = get_connection()
cur = conn.cursor()

cur.executemany(
    "insert into admin (name, email, password_hash, access_level) VALUES (%s, %s, %s, %s)",
    [
        ("Rumki Hossain", "rumki.admin@gmail.com", PW, "super"),
        ("Muahhidul Islam Rishti",    "Rishti.admin@gmail.com",  PW, "moderator"),
    ],
)


cur.executemany(
    """insert into users (name, email, phone, password_hash, gender, date_of_birth, location, bio)
       VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
    [
        ("Tasfia",  "Tasfia@mail.com",  "123456", PW, "female",   "2000-03-14", "Dhaka", "Loves movies and street food."),
        ("Sumaiya", "Sumaiya@mail.com", "1234567", PW, "female", "2001-07-22", "Dhaka", "Weekend walker, movie fan."),
        ("Maisha", "Maisha@mail.com", "1234568", PW, "female",   "1999-11-05", "Dhaka", "Foodie and concert lover."),
        ("Ayesha","Ayesha@mail.com","1234569", PW, "female", "2000-01-30", "Dhaka", "Always up for a new restaurant."),
        ("Jannat",  "Jannat@mail.com",  "1234561", PW, "female",   "1998-09-18", "Dhaka", "Early morning walker."),
        ("Sadia", "Sadia@mail.com",  "1234562", PW, "female", "2002-05-09", "Dhaka", "Shopping buddy wanted."),
    ],
)


cur.executemany(
    "insert into activity (name, description) VALUES (%s, %s)",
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
       VALUES (%s, %s, %s, %s, %s, %s)""",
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
         (user_id, verified_by, nid_number, doc_type, doc_file, status, reviewed_at)
       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
    [
        (1, 1,    "1990123456781", "NID", "uploads/nid_rahim.jpg",  "approved", "2026-11-01 10:00:00"),
        (2, 1,    "1990123456782", "NID", "uploads/nid_nusrat.jpg", "approved", "2026-11-01 10:30:00"),
        (3, 2,    "1990123456783", "NID", "uploads/nid_tanvir.jpg", "approved", "2026-11-02 09:15:00"),
        (4, 2,    "1990123456784", "NID", "uploads/nid_ayesha.jpg", "approved", "2026-11-02 09:45:00"),
        (5, None, "1990123456785", "NID", "uploads/nid_imran.jpg",  "pending",  None),
        (6, 1,    "1990123456786", "NID", "uploads/nid_sadia.jpg",  "rejected", "2026-11-03 11:00:00"),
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
    "insert into availability (user_id, avail_date, start_time, end_time) VALUES (%s, %s, %s, %s)",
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
       VALUES (%s, %s, %s, %s, %s, %s)""",
    [
        (1, 2, 1, "2026-12-05", "18:00", "completed"), 
        (3, 4, 2, "2026-12-22", "20:00", "accepted"),  
        (1, 4, 1, "2026-12-20", "17:30", "pending"),    
    ],
)


cur.executemany(
    """insert into booking
         (match_id, venue_id, custom_place, booking_date, booking_time, is_discounted, status)
       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
    [
        (1, 1,None,"2026-12-05","18:00",True,"completed"),  
        (2, None, "Local Tea Garden","2026-12-22", "20:00", False, "requested"), 
    ],
)

cur.executemany(
    "insert into review (match_id, reviewer_id, reviewee_id, rating, comment) VALUES (%s, %s, %s, %s, %s)",
    [
        (1, 1, 2, 5, "Great company, really enjoyed the movie."),
        (1, 2, 1, 4, "Friendly and on time."),
    ],
)

cur.execute(
    """insert into report
         (reporter_id, reported_user_id, handled_by, reason, description, status, action_taken)
       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
    (2, 6, 1, "Inappropriate messages", "Sent rude messages in chat.", "resolved", "warning"),
)

conn.commit()
cur.close()
conn.close()
print("Sample data inserted.")