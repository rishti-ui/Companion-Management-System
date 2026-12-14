import datetime

import psycopg2
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db import get_connection

router = APIRouter(prefix="/availability", tags=["Availability"])


class Slot(BaseModel):
    user_id: int
    avail_date: datetime.date        
    start_time: datetime.time        
    end_time: datetime.time          


@router.post("")
def add_slot(data: Slot):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """INSERT INTO availability (user_id, avail_date, start_time, end_time)
               VALUES (%s, %s, %s, %s)
               RETURNING availability_id""",
            (data.user_id, data.avail_date, data.start_time, data.end_time),
        )
        availability_id = cur.fetchone()[0]
        conn.commit()
    except psycopg2.errors.CheckViolation:
        conn.rollback()
        raise HTTPException(400, "end_time must be later than start_time")
    except psycopg2.errors.ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(404, "User not found")
    finally:
        cur.close()
        conn.close()
    return {"message": "Slot added", "availability_id": availability_id}


@router.get("/user/{user_id}")
def my_slots(user_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT availability_id, avail_date, start_time, end_time
           FROM availability
           WHERE user_id = %s
           ORDER BY avail_date, start_time""",
        (user_id,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {"availability_id": r[0], "avail_date": r[1],
         "start_time": r[2], "end_time": r[3]}
        for r in rows
    ]


@router.delete("/{availability_id}")
def delete_slot(availability_id: int, user_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM availability WHERE availability_id = %s AND user_id = %s",
        (availability_id, user_id),
    )
    deleted = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()
    if deleted == 0:
        raise HTTPException(404, "Slot not found for this user")
    return {"message": "Slot deleted"}