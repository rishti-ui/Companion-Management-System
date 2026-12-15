from fastapi import APIRouter, HTTPException

from db import get_connection

router = APIRouter(prefix="/users", tags=["Users (admin)"])


@router.get("")
def list_users(admin_id: int):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("select 1 from admin where admin_id = %s", (admin_id,))
        if cur.fetchone() is None:
            raise HTTPException(403, "Only an admin can see the user list")

        cur.execute(
            """select u.user_id, u.name, u.email, u.phone, u.gender,
                      u.date_of_birth, u.location,
                      coalesce((select v.status
                                from verification v
                                where v.user_id = u.user_id
                                order by v.submitted_at desc, v.doc_id desc
                                limit 1), 'not submitted') as verification
               from users u
               order by u.user_id"""
        )
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return [
        {"user_id": r[0], "name": r[1], "email": r[2], "phone": r[3],
         "gender": r[4], "date_of_birth": r[5], "location": r[6],
         "verification": r[7]}
        for r in rows
    ]