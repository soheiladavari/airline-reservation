from app.db import get_connection

class UserRepository:
    def create(self, username, first_name, last_name, password_hash):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO users(user_name, first_name, last_name, password_hash)
                   VALUES (%s, %s, %s, %s) RETURNING id, user_name, role""",
                (username, first_name, last_name, password_hash))
            return cur.fetchone()

    def by_username(self, username):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, username, first_name, last_name, password_hash, role, credit FROM users WHERE username=%s", (username,))
            return cur.fetchone()

    def list_all(self):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT id, username, first_name, last_name, role, credit FROM users ORDER BY id")
            return cur.fetchall()

class AirportRepository:
    def create(self, code, name, city, country, lat, lon):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("""INSERT INTO airports(code,name,city,country,latitude,longitude)
                VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""", (code.upper(),name,city,country,lat,lon))
            return cur.fetchone()[0]

    def list_all(self):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT id,code,name,city,country,latitude,longitude FROM airports ORDER BY code")
            return cur.fetchall()

    def update_city(self, airport_id, city):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("UPDATE airports SET city=%s WHERE id=%s", (city,airport_id))
            return cur.rowcount

    def delete(self, airport_id):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM airports WHERE id=%s", (airport_id,))
            return cur.rowcount

class FlightRepository:
    def create(self, values):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("""INSERT INTO flights
                (flight_number,origin_airport_id,destination_airport_id,departure_time,arrival_time,price,capacity)
                VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""", values)
            return cur.fetchone()[0]

    def list_available(self):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT f.id,f.flight_number,o.code,o.city,d.code,d.city,
                f.departure_time,f.arrival_time,f.price,f.capacity,
                (f.capacity-COUNT(t.id) FILTER (WHERE t.status='confirmed')) AS seats_left,
                f.status
                FROM flights f JOIN airports o ON o.id=f.origin_airport_id
                JOIN airports d ON d.id=f.destination_airport_id
                LEFT JOIN tickets t ON t.flight_id=f.id WHERE f.status = 'scheduled'
                GROUP BY f.id,o.code,o.city,d.code,d.city
                HAVING COUNT(t.id) FILTER (
                    WHERE t.status = 'confirmed'
                    ) >0
                ORDER BY f.departure_time""")
            return cur.fetchall()

    def get_details(self, flight_id):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT f.id,f.flight_number,f.departure_time,f.arrival_time,f.price,
                f.capacity,f.status,o.city,o.latitude,o.longitude,d.city,d.latitude,d.longitude
                FROM flights f JOIN airports o ON o.id=f.origin_airport_id
                JOIN airports d ON d.id=f.destination_airport_id WHERE f.id=%s""", (flight_id,))
            return cur.fetchone()

    def update_status(self, flight_id, status):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("UPDATE flights SET status=%s WHERE id=%s", (status,flight_id))
            return cur.rowcount

    def delete(self, flight_id):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("DELETE FROM flights WHERE id=%s", (flight_id,))
            return cur.rowcount

class WalletRepository:
    def balance(self, user_id):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT credit FROM users WHERE id=%s", (user_id,))
            row = cur.fetchone()
            return row[0] if row else None

    def deposit(self, user_id, amount):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("UPDATE users SET credit=credit+%s WHERE id=%s RETURNING credit", (amount,user_id))
            row = cur.fetchone()
            if row is None:
                raise ValueError("User not found")
            cur.execute("INSERT INTO transactions(user_id,amount,transaction_type,description) VALUES (%s,%s,'deposit','Wallet top-up')", (user_id,amount))
            return row[0]

class TicketRepository:
    def buy(self, user_id, flight_id):
        from app.errors import InsufficientBalanceError, FlightUnavailableError
        from datetime import datetime, timezone
        with get_connection() as conn, conn.cursor() as cur:
            # Locking this flight row serializes competing purchases for its last seat.
            cur.execute("SELECT price,capacity,status,departure_time FROM flights WHERE id=%s FOR UPDATE", (flight_id,))
            flight = cur.fetchone()
            if not flight:
                raise FlightUnavailableError("Flight does not exist.")
            price, capacity, status, departure = flight
            cur.execute("SELECT COUNT(*) FROM tickets WHERE flight_id=%s AND status='confirmed'", (flight_id,))
            sold = cur.fetchone()[0]
            if status != 'scheduled' or departure <= datetime.now(timezone.utc) or sold >= capacity:
                raise FlightUnavailableError("This flight is not available for purchase.")
            cur.execute("SELECT credit FROM users WHERE id=%s FOR UPDATE", (user_id,))
            user = cur.fetchone()
            if not user:
                raise ValueError("User not found")
            if user[0] < price:
                raise InsufficientBalanceError("Your wallet balance is not enough.")
            cur.execute("UPDATE users SET credit=credit-%s WHERE id=%s", (price,user_id))
            cur.execute("INSERT INTO tickets(user_id,flight_id,purchase_price) VALUES (%s,%s,%s) RETURNING tracking_code", (user_id,flight_id,price))
            tracking = cur.fetchone()[0]
            cur.execute("INSERT INTO transactions(user_id,amount,transaction_type,description) VALUES (%s,%s,'purchase',%s)", (user_id,price,f'Ticket purchase: {tracking}'))
            return tracking, price

    def for_user(self, user_id):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("""SELECT t.tracking_code,t.purchase_price,t.purchased_at,t.status,
                f.flight_number,o.city,d.city,f.departure_time
                FROM tickets t JOIN flights f ON f.id=t.flight_id
                JOIN airports o ON o.id=f.origin_airport_id
                JOIN airports d ON d.id=f.destination_airport_id
                WHERE t.user_id=%s ORDER BY t.purchased_at DESC""", (user_id,))
            return cur.fetchall()

    def transactions_for_user(self, user_id):
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("SELECT amount,transaction_type,status,description,created_at FROM transactions WHERE user_id=%s ORDER BY created_at DESC", (user_id,))
            return cur.fetchall()
