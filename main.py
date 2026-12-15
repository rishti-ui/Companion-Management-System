from fastapi import FastAPI
from db import get_connection
from routers import auth,venues,verification,activities,availability,matches,bookings,users
from fastapi.staticfiles import StaticFiles
import os

app = FastAPI(title="Rumkis Dating App")

app.include_router(auth.router)
app.include_router(auth.router)
app.include_router(verification.router)
app.include_router(activities.router)
app.include_router(availability.router)
app.include_router(matches.router)
app.include_router(venues.router)
app.include_router(bookings.router)
app.include_router(users.router)

@app.get("/")
def home():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT version();")
    version = cur.fetchone()[0]
    cur.close()
    conn.close()
    return {"message": "Connected to PostgreSQL", "version": version}

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
app.mount("/app", StaticFiles(directory=STATIC_DIR, html=True), name="app")