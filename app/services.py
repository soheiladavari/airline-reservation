from datetime import datetime, timezone
from decimal import Decimal
from app.repositories import UserRepository, AirportRepository, FlightRepository, WalletRepository, TicketRepository
from app.security import hash_password, verify_password
from app.errors import AuthenticationError, ValidationError

class AuthService:
    def __init__(self):
        self.users = UserRepository()

    def register(self, username, first, last, password):
        try:
            return self.users.create(username.strip(), first.strip(), last.strip(), hash_password(password))
        except Exception as exc:
            if 'unique' in str(exc).lower():
                raise ValidationError("That username is already taken.") from exc
            raise

    def login(self, username, password):
        user = self.users.by_username(username.strip())
        if not user or not verify_password(password, user[4]):
            raise AuthenticationError("Invalid username or password.")
        return {"id": user[0], "username": user[1], "first_name": user[2], "last_name": user[3], "role": user[5]}

class AdminService:
    def __init__(self):
        self.airports, self.flights, self.users = AirportRepository(), FlightRepository(), UserRepository()

    def add_airport(self, code, name, city, country, lat, lon):
        if len(code) != 3:
            raise ValidationError("Airport code must have exactly 3 characters.")
        return self.airports.create(code, name, city, country, float(lat), float(lon))

    def add_flight(self, number, origin, destination, departure, arrival, price, capacity):
        dep = datetime.fromisoformat(departure)
        arr = datetime.fromisoformat(arrival)
        if dep.tzinfo is None or arr.tzinfo is None:
            raise ValidationError("Enter timezone-aware ISO datetimes, e.g. 2027-01-15T10:00:00+03:30")
        if arr <= dep or origin == destination or Decimal(price) <= 0 or int(capacity) <= 0:
            raise ValidationError("Invalid flight dates, route, price, or capacity.")
        return self.flights.create((number,origin,destination,dep,arr,Decimal(price),int(capacity)))

class WalletService:
    def __init__(self):
        self.repo = WalletRepository()

    def deposit(self, user_id, amount):
        amount = Decimal(str(amount))
        if amount <= 0:
            raise ValidationError("Deposit amount must be positive.")
        return self.repo.deposit(user_id, amount)

class BookingService:
    def __init__(self):
        self.tickets = TicketRepository()

    def buy(self, user_id, flight_id):
        return self.tickets.buy(user_id, flight_id)

class WeatherService:
    URL = "https://api.open-meteo.com/v1/forecast"
    _cache = {}

    def current(self, latitude, longitude):
        import time, requests
        key = (round(float(latitude), 3), round(float(longitude), 3))
        cached = self._cache.get(key)
        if cached and time.time() - cached[0] < 300:
            return cached[1]
        try:
            response = requests.get(self.URL, params={
                "latitude": latitude, "longitude": longitude,
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m"
            }, timeout=5)
            response.raise_for_status()
            current = response.json().get("current")
            if not current:
                return None
            result = {
                "temperature": current.get("temperature_2m"),
                "humidity": current.get("relative_humidity_2m"),
                "wind": current.get("wind_speed_10m")
            }
            self._cache[key] = (time.time(), result)
            return result
        except (requests.RequestException, ValueError):
            return None
