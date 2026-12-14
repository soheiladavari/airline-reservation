from datetime import datetime, timedelta, timezone
from decimal import Decimal
from db import get_connection

def seed():
    with get_connection() as conn, conn.cursor() as cur:
        airports = [
            ('IKA','Imam Khomeini International Airport','Tehran','Iran',35.4161,51.1522),
            ('SYZ','Shiraz International Airport','Shiraz','Iran',29.5392,52.5898),
            ('LHR','Heathrow Airport','London','United Kingdom',51.4700,-0.4543),
        ]
        for a in airports:
            cur.execute("""INSERT INTO airports(code,name,city,country,latitude,longitude)
                VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT(code) DO NOTHING""", a)
        cur.execute("SELECT id FROM airports WHERE code='IKA'"); ika=cur.fetchone()[0]
        cur.execute("SELECT id FROM airports WHERE code='SYZ'"); syz=cur.fetchone()[0]
        cur.execute("""INSERT INTO flights(flight_number,origin_airport_id,destination_airport_id,
            departure_time,arrival_time,price,capacity)
            SELECT 'IR-701',%s,%s,%s,%s,%s,120
            WHERE NOT EXISTS (SELECT 1 FROM flights WHERE flight_number='IR-701' AND departure_time=%s)""",
            (ika,syz,datetime.now(timezone.utc)+timedelta(days=2),datetime.now(timezone.utc)+timedelta(days=2,hours=1),Decimal('75.00'),datetime.now(timezone.utc)+timedelta(days=2)))
    print("Sample airports and flight inserted (if not already present).")

if __name__ == '__main__':
    seed()
