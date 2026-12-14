import psycopg2
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from db import get_connection

router = APIRouter(prefix="/verification", tags=["verification"])


class SubmitData(BaseModel):
    user_id: int
    nid_number: str = Field(min_length=1, max_length=30)


class ReviewData(BaseModel):
    admin_id: int
    status: str          


@router.post("/submit")
def submit_verification(data: SubmitData):
    conn = get_connection()
    cur = conn.cursor()
    try:
        
        cur.execute(
            """SELECT status FROM verification
               WHERE user_id = %s AND status IN ('pending', 'approved')""",
            (data.user_id,),
        )
        existing = cur.fetchone()
        if existing:
            raise HTTPException(400, f"You already have a {existing[0]} verification")

        cur.execute(
            """INSERT INTO verification (user_id, nid_number)
               VALUES (%s, %s)
               RETURNING doc_id""",
            (data.user_id, data.nid_number),
        )
        doc_id = cur.fetchone()[0]
        conn.commit()
    except psycopg2.errors.ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(404, "User not found")
    finally:
        cur.close()
        conn.close()
    return {"message": "Submitted. Waiting for admin review.",
            "doc_id": doc_id, "status": "pending"}


@router.get("/user/{user_id}")
def my_verifications(user_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT doc_id, nid_number, status, submitted_at, reviewed_at
           FROM verification
           WHERE user_id = %s
           ORDER BY submitted_at DESC""",
        (user_id,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {"doc_id": r[0], "nid_number": r[1], "status": r[2],
         "submitted_at": r[3], "reviewed_at": r[4]}
        for r in rows
    ]

@router.get("/pending")
def pending_verifications():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT v.doc_id, u.user_id, u.name, u.email,
                  v.nid_number, v.submitted_at
           FROM verification v
           JOIN users u ON u.user_id = v.user_id
           WHERE v.status = 'pending'
           ORDER BY v.submitted_at"""
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {"doc_id": r[0], "user_id": r[1], "name": r[2], "email": r[3],
         "nid_number": r[4], "submitted_at": r[5]}
        for r in rows
    ]

@router.put("/{doc_id}/review")
def review_verification(doc_id: int, data: ReviewData):
    if data.status not in ("approved", "rejected"):
        raise HTTPException(400, "status must be 'approved' or 'rejected'")

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """UPDATE verification
               SET status = %s, verified_by = %s, reviewed_at = CURRENT_TIMESTAMP
               WHERE doc_id = %s AND status = 'pending'
               RETURNING doc_id""",
            (data.status, data.admin_id, doc_id),
        )
        if cur.fetchone() is None:
            conn.rollback()
            raise HTTPException(404, "No pending verification with that doc_id")
        conn.commit()
    except psycopg2.errors.ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(404, "Admin not found")
    finally:
        cur.close()
        conn.close()
    return {"message": f"Verification {data.status}", "doc_id": doc_id}