import datetime

import psycopg2
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db import get_connection

router = APIRouter(prefix="/bookings", tags=["Bookings"])



class BookingRequest(BaseModel):
    user_id: int
    match_id: int
    venue_id: int | None = None          
    custom_place: str | None = None      
    booking_date: datetime.date          
    booking_time: datetime.time         


class AdminStatus(BaseModel):
    admin_id: int
    status: str                          


class UserAction(BaseModel):
    user_id: int



@router.post("/request")
def request_booking(data: BookingRequest):
    
    if (data.venue_id is None) == (data.custom_place is None):
        raise HTTPException(400, "Give either venue_id or custom_place, not both or neither")

    conn = get_connection()
    cur = conn.cursor()
    try:
        
        cur.execute(
            "select requester_id, receiver_id, status from matches where match_id = %s",
            (data.match_id,),
        )
        m = cur.fetchone()
        if m is None:
            raise HTTPException(404, "Match not found")
        if data.user_id not in (m[0], m[1]):
            raise HTTPException(403, "You are not part of this match")
        if m[2] != "accepted":
            raise HTTPException(400, "Bookings are only allowed for accepted matches")

        
        cur.execute(
            """select 1 from booking
               where match_id = %s and status in ('requested', 'confirmed')""",
            (data.match_id,),
        )
        if cur.fetchone():
            raise HTTPException(400, "This match already has an open booking")

        
        is_discounted = False
        discount_pct = 0
        if data.venue_id is not None:
            cur.execute(
                "select is_partner, discount_pct from venue where venue_id = %s",
                (data.venue_id,),
            )
            v = cur.fetchone()
            if v is None:
                raise HTTPException(404, "Venue not found")
            is_discounted = v[0]
            discount_pct = v[1] if v[0] else 0

        cur.execute(
            """insert into booking
                 (match_id, venue_id, custom_place, booking_date, booking_time, is_discounted)
               values (%s, %s, %s, %s, %s, %s)
               returning booking_id""",
            (data.match_id, data.venue_id, data.custom_place,
             data.booking_date, data.booking_time, is_discounted),
        )
        booking_id = cur.fetchone()[0]
        conn.commit()
    finally:
        cur.close()
        conn.close()
    return {
        "message": "Booking requested. Waiting for admin confirmation.",
        "booking_id": booking_id,
        "is_discounted": is_discounted,
        "discount_pct": discount_pct,
        "status": "requested",
    }


@router.get("/user/{user_id}")
def my_bookings(user_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """select b.booking_id, b.match_id,
                  coalesce(v.name, b.custom_place) as place,
                  b.booking_date, b.booking_time, b.is_discounted,
                  case when b.is_discounted then v.discount_pct else 0 end as discount_pct,
                  b.status
           from booking b
           join matches m    on m.match_id = b.match_id
           left join venue v on v.venue_id = b.venue_id
           where m.requester_id = %s or m.receiver_id = %s
           order by b.booking_date desc, b.booking_time desc""",
        (user_id, user_id),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {"booking_id": r[0], "match_id": r[1], "place": r[2], "date": r[3],
         "time": r[4], "is_discounted": r[5], "discount_pct": r[6], "status": r[7]}
        for r in rows
    ]



@router.get("/pending")
def pending_bookings():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """select b.booking_id, u1.name, u2.name, a.name,
                  coalesce(v.name, b.custom_place) as place,
                  b.booking_date, b.booking_time, b.is_discounted
           from booking b
           join matches m    on m.match_id = b.match_id
           join users u1     on u1.user_id = m.requester_id
           join users u2     on u2.user_id = m.receiver_id
           join activity a   on a.activity_id = m.activity_id
           left join venue v on v.venue_id = b.venue_id
           where b.status = 'requested'
           order by b.booking_date, b.booking_time"""
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {"booking_id": r[0], "user_1": r[1], "user_2": r[2], "activity": r[3],
         "place": r[4], "date": r[5], "time": r[6], "is_discounted": r[7]}
        for r in rows
    ]


ALLOWED = {
    "confirmed": ("requested",),
    "cancelled": ("requested", "confirmed"),
    "completed": ("confirmed",),
}


@router.put("/{booking_id}/status")
def admin_set_status(booking_id: int, data: AdminStatus):
    if data.status not in ALLOWED:
        raise HTTPException(400, "status must be confirmed, cancelled or completed")

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("select 1 from admin where admin_id = %s", (data.admin_id,))
        if cur.fetchone() is None:
            raise HTTPException(403, "Only an admin can change booking status")

        cur.execute(
            """update booking set status = %s
               where booking_id = %s and status = any(%s)
               returning booking_id""",
            (data.status, booking_id, list(ALLOWED[data.status])),
        )
        if cur.fetchone() is None:
            conn.rollback()
            raise HTTPException(400, "Booking not found or its current status does not allow this change")
        conn.commit()
    finally:
        cur.close()
        conn.close()
    return {"message": f"Booking {data.status}", "booking_id": booking_id}


@router.put("/{booking_id}/cancel")
def user_cancel(booking_id: int, data: UserAction):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """update booking b set status = 'cancelled'
               from matches m
               where b.booking_id = %s
                 and m.match_id = b.match_id
                 and (m.requester_id = %s or m.receiver_id = %s)
                 and b.status in ('requested', 'confirmed')
               returning b.booking_id""",
            (booking_id, data.user_id, data.user_id),
        )
        if cur.fetchone() is None:
            conn.rollback()
            raise HTTPException(404, "No open booking with that id for this user")
        conn.commit()
    finally:
        cur.close()
        conn.close()
    return {"message": "Booking cancelled", "booking_id": booking_id}