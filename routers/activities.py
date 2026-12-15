import psycopg2
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from db import get_connection

router = APIRouter(prefix="/activities", tags=["Activities and Preferences"])


class NewActivity(BaseModel):
    admin_id: int
    name: str = Field(min_length=1, max_length=50)
    description: str | None = None


class Preference(BaseModel):
    user_id: int
    activity_id: int


@router.get("")
def list_activities():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("select activity_id, name, description from activity order by activity_id")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"activity_id": r[0], "name": r[1], "description": r[2]} for r in rows]


@router.post("")
def add_activity(data: NewActivity):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("select 1 from admin where admin_id = %s", (data.admin_id,))
        if cur.fetchone() is None:
            raise HTTPException(403, "Only an admin can add activities")

        cur.execute(
            """insert into activity (name, description)
               values (%s, %s) returning activity_id""",
            (data.name, data.description),
        )
        activity_id = cur.fetchone()[0]
        conn.commit()
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(400, "That activity already exists")
    finally:
        cur.close()
        conn.close()
    return {"message": "Activity added", "activity_id": activity_id}


@router.post("/preferences")
def add_preference(data: Preference):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "insert into user_activity (user_id, activity_id) values (%s, %s)",
            (data.user_id, data.activity_id),
        )
        conn.commit()
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        raise HTTPException(400, "You already chose this activity")
    except psycopg2.errors.ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(404, "User or activity not found")
    finally:
        cur.close()
        conn.close()
    return {"message": "Activity added to your preferences"}


@router.get("/preferences/{user_id}")
def my_preferences(user_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """select a.activity_id, a.name
           from user_activity ua
           join activity a on a.activity_id = ua.activity_id
           where ua.user_id = %s
           order by a.name""",
        (user_id,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"activity_id": r[0], "name": r[1]} for r in rows]


@router.delete("/preferences/{user_id}/{activity_id}")
def remove_preference(user_id: int, activity_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "delete from user_activity where user_id = %s and activity_id = %s",
        (user_id, activity_id),
    )
    deleted = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()
    if deleted == 0:
        raise HTTPException(404, "That preference does not exist")
    return {"message": "Preference removed"}