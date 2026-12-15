import datetime

import psycopg2
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db import get_connection

router = APIRouter(prefix="/matches", tags=["Matching"])

class MatchRequest(BaseModel):
    requester_id: int
    receiver_id: int
    activity_id: int
    match_date: datetime.date      
    match_time: datetime.time      


class RespondData(BaseModel):
    user_id: int
    action: str                    

class UserAction(BaseModel):
    user_id: int


def require_verified(cur, user_id: int):
    cur.execute(
        "select 1 from verification where user_id = %s and status = 'approved'",
        (user_id,),
    )
    if cur.fetchone() is None:
        raise HTTPException(403, f"User {user_id} is not verified yet")


@router.get("/suggestions/{user_id}")
def suggestions(user_id: int, activity_id: int | None = None):
    conn = get_connection()
    cur = conn.cursor()
    try:
        require_verified(cur, user_id)
        cur.execute(
            """
            select u.user_id, u.name, a.activity_id, a.name as activity,
                   av1.avail_date,
                   greatest(av1.start_time, av2.start_time) as overlap_start,
                   least(av1.end_time, av2.end_time)        as overlap_end
            from user_activity ua1
            join user_activity ua2
                 on ua2.activity_id = ua1.activity_id
                and ua2.user_id <> ua1.user_id
            join users u     on u.user_id = ua2.user_id
            join activity a  on a.activity_id = ua1.activity_id
            join availability av1 on av1.user_id = ua1.user_id
            join availability av2 on av2.user_id = ua2.user_id
                 and av2.avail_date = av1.avail_date
                 and av1.start_time < av2.end_time
                 and av2.start_time < av1.end_time
            where ua1.user_id = %s
              and (%s::int is NULL or ua1.activity_id = %s::int)
              and exists (select 1 from verification v
                          WHERE v.user_id = u.user_id AND v.status = 'approved')
            ORDER BY av1.avail_date, overlap_start, u.name
            """,
            (user_id, activity_id, activity_id),
        )
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return [
        {"user_id": r[0], "name": r[1], "activity_id": r[2], "activity": r[3],
         "date": r[4], "overlap_start": r[5], "overlap_end": r[6]}
        for r in rows
    ]


@router.post("/request")
def send_request(data: MatchRequest):
    if data.requester_id == data.receiver_id:
        raise HTTPException(400, "You cannot match with yourself")

    conn = get_connection()
    cur = conn.cursor()
    try:
        # both users must be verified
        require_verified(cur, data.requester_id)
        require_verified(cur, data.receiver_id)

        # both users must have chosen this activity
        for uid in (data.requester_id, data.receiver_id):
            cur.execute(
                "select 1 from user_activity where user_id = %s and activity_id = %s",
                (uid, data.activity_id),
            )
            if cur.fetchone() is None:
                raise HTTPException(400, f"User {uid} did not choose this activity")

        # both users must be free at the proposed date and time
        for uid in (data.requester_id, data.receiver_id):
            cur.execute(
                """select 1 from availability
                   where user_id = %s and avail_date = %s
                     and start_time <= %s and end_time > %s""",
                (uid, data.match_date, data.match_time, data.match_time),
            )
            if cur.fetchone() is None:
                raise HTTPException(400, f"User {uid} is not free at that date and time")

        # no duplicate open request for the same pair, activity and date
        cur.execute(
            """select 1 from matches
               where requester_id = %s and receiver_id = %s
                 and activity_id = %s and match_date = %s
                 and status in ('pending', 'accepted')""",
            (data.requester_id, data.receiver_id, data.activity_id, data.match_date),
        )
        if cur.fetchone():
            raise HTTPException(400, "You already sent this request")

        cur.execute(
            """insert into matches
                 (requester_id, receiver_id, activity_id, match_date, match_time)
               values (%s, %s, %s, %s, %s)
               returning match_id""",
            (data.requester_id, data.receiver_id, data.activity_id,
             data.match_date, data.match_time),
        )
        match_id = cur.fetchone()[0]
        conn.commit()
    except psycopg2.errors.ForeignKeyViolation:
        conn.rollback()
        raise HTTPException(404, "User or activity not found")
    finally:
        cur.close()
        conn.close()
    return {"message": "Match request sent", "match_id": match_id, "status": "pending"}


# ---------- 3. list my matches ----------
@router.get("/user/{user_id}")
def my_matches(user_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT m.match_id, u1.name AS requester, u2.name AS receiver,
                  a.name AS activity, m.match_date, m.match_time, m.status
           from matches m
           join users u1   on u1.user_id = m.requester_id
           join users u2   on u2.user_id = m.receiver_id
           join activity a on a.activity_id = m.activity_id
           where m.requester_id = %s or m.receiver_id = %s
           order by m.match_date desc, m.match_time desc""",
        (user_id, user_id),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {"match_id": r[0], "requester": r[1], "receiver": r[2], "activity": r[3],
         "date": r[4], "time": r[5], "status": r[6]}
        for r in rows
    ]


@router.put("/{match_id}/respond")
def respond(match_id: int, data: RespondData):
    if data.action not in ("accept", "reject"):
        raise HTTPException(400, "action must be 'accept' or 'reject'")
    new_status = "accepted" if data.action == "accept" else "rejected"

    conn = get_connection()
    cur = conn.cursor()
    try:
        require_verified(cur, data.user_id)
        # only the receiver can respond, and only to a pending request
        cur.execute(
            """update matches set status = %s
               where match_id = %s and receiver_id = %s and status = 'pending'
               returning match_id""",
            (new_status, match_id, data.user_id),
        )
        if cur.fetchone() is None:
            conn.rollback()
            raise HTTPException(404, "No pending request for you with that match_id")
        conn.commit()
    finally:
        cur.close()
        conn.close()
    return {"message": f"Match {new_status}", "match_id": match_id}


@router.put("/{match_id}/cancel")
def cancel(match_id: int, data: UserAction):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """update matches SET status = 'cancelled'
               where match_id = %s
                 and (requester_id = %s OR receiver_id = %s)
                 and status IN ('pending', 'accepted')
               returning match_id""",
            (match_id, data.user_id, data.user_id),
        )
        if cur.fetchone() is None:
            conn.rollback()
            raise HTTPException(404, "No open match with that id for this user")
        conn.commit()
    finally:
        cur.close()
        conn.close()
    return {"message": "Match cancelled", "match_id": match_id}



@router.put("/{match_id}/complete")
def complete(match_id: int, data: UserAction):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """update matches SET status = 'completed'
               where match_id = %s
                 and (requester_id = %s OR receiver_id = %s)
                 and status = 'accepted'
               returning match_id""",
            (match_id, data.user_id, data.user_id),
        )
        if cur.fetchone() is None:
            conn.rollback()
            raise HTTPException(404, "No accepted match with that id for this user")
        conn.commit()
    finally:
        cur.close()
        conn.close()
    return {"message": "Match completed", "match_id": match_id}