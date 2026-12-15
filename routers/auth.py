import bcrypt
import psycopg2
from pydantic import BaseModel,Field
from fastapi import APIRouter , HTTPException
from db import get_connection

router = APIRouter(prefix="/auth", tags=["Authentication"])

class UserReg(BaseModel):
    name: str =Field(min_length=1 , max_length=100)
    email: str =Field(max_length=100)
    phone: str =Field(max_length=20)
    password: str =Field(min_length=6)
    gender:str | None = None
    date_of_birth : str
    location: str | None = None
    bio: str | None = None 

class loginData(BaseModel):
    email: str
    password: str

def hash_pass(pw: str) -> str :
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()

def check_pass(pw:str , hashed: str) -> bool :
    return bcrypt.checkpw(pw.encode(), hashed.encode())


@router.post("/register")
def user_reg(data : UserReg):
    sql = """
        INSERT INTO users (name, email, phone, password_hash, gender,date_of_birth, location, bio)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING user_id
    """

    conn = get_connection()
    cur = conn.cursor()

    try : 
        cur.execute(sql , (
            data.name, data.email, data.phone, hash_pass(data.password),
            data.gender, data.date_of_birth, data.location, data.bio,)
            )
        user_id = cur.fetchone()[0]
        conn.commit()
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(400, "Email or Phone already registered!")
    finally:
        cur.close()
        conn.close()
    return {"message": "Registered. Next step: submit your NID for verification.","user_id": user_id}    

@router.post("/login")
def login_user(data: loginData):
    sql = """
        SELECT u.user_id, u.name, u.password_hash,
               (SELECT v.status
                FROM verification v
                WHERE v.user_id = u.user_id
                ORDER BY v.submitted_at DESC
                LIMIT 1) AS verification_status
        FROM users u
        WHERE u.email = %s
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, (data.email,))
    row = cur.fetchone()
    cur.close()
    conn.close()

    if row is None or not check_pass(data.password, row[2]):
        raise HTTPException(401, "Wrong email or password")

    return {
        "message": "Login successful",
        "user_id": row[0],
        "name": row[1],
        "verification_status": row[3] or "not submitted",
    }


@router.post("/admin/login")
def login_admin(data: loginData):
    sql = "SELECT admin_id, name, password_hash, access_level FROM admin WHERE email = %s"
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, (data.email,))
    row = cur.fetchone()
    cur.close()
    conn.close()

    if row is None or not check_pass(data.password, row[2]):
        raise HTTPException(401, "Wrong email or password")

    return {
        "message": "Admin login successful",
        "admin_id": row[0],
        "name": row[1],
        "access_level": row[3],
    }
