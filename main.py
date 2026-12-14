from fastapi import FastAPI
from db import get_connection

app = FastAPI(title="Companion Management System")

@app.get("/")
def home():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT version();")
    version = cur.fetchone()[0]
    cur.close()
    conn.close()
    return {"message": "Connected to PostgreSQL", "version": version}