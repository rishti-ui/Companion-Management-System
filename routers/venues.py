import psycopg2
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from db import get_connection

router = APIRouter(prefix="/venues", tags=["Venues"])


class NewVenue(BaseModel):
    admin_id: int
    name: str = Field(min_length=1, max_length=100)
    venue_type: str = Field(max_length=30)       
    address: str = Field(max_length=255)
    city: str = Field(max_length=50)
    is_partner: bool = False
    discount_pct: float = 0                      


@router.get("")
def list_venues(partner_only: bool = False, venue_type: str | None = None):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """select venue_id, name, venue_type, address, city, is_partner, discount_pct
           from venue
           where (%s = false or is_partner = true)
             and (%s::text is null or venue_type = %s::text)
           order by is_partner desc, name""",
        (partner_only, venue_type, venue_type),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {"venue_id": r[0], "name": r[1], "venue_type": r[2], "address": r[3],
         "city": r[4], "is_partner": r[5], "discount_pct": r[6]}
        for r in rows
    ]



@router.post("")
def add_venue(data: NewVenue):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("select 1 from admin where admin_id = %s", (data.admin_id,))
        if cur.fetchone() is None:
            raise HTTPException(403, "Only an admin can add venues")

        cur.execute(
            """insert into venue (name, venue_type, address, city, is_partner, discount_pct)
               values (%s, %s, %s, %s, %s, %s)
               returning venue_id""",
            (data.name, data.venue_type, data.address, data.city,
             data.is_partner, data.discount_pct),
        )
        venue_id = cur.fetchone()[0]
        conn.commit()
    except psycopg2.errors.CheckViolation:
        conn.rollback()
        raise HTTPException(
            400, "discount_pct must be 0-100, and only partner venues can have a discount")
    finally:
        cur.close()
        conn.close()
    return {"message": "Venue added", "venue_id": venue_id}