from decimal import Decimal
from app.services import AuthService, AdminService, WalletService, BookingService, WeatherService
from app.repositories import AirportRepository, FlightRepository, TicketRepository, UserRepository
from app.errors import AppError

auth, admin, wallet, booking = AuthService(), AdminService(), WalletService(), BookingService()
airports, flights, tickets, users = AirportRepository(), FlightRepository(), TicketRepository(), UserRepository()
weather = WeatherService()

def show_flights():
    rows = flights.list_available()
    if not rows:
        print("No flights found.")
    for r in rows:
        print(f"ID:{r[0]} | {r[1]} | {r[2]} ({r[3]}) -> {r[4]} ({r[5]}) | Depart:{r[6]} | Arrive:{r[7]} | Price:{r[8]} | Seats:{r[9]} | Status:{r[11]}")

def flight_details():
    fid = int(input("Flight ID: "))
    row = flights.get_details(fid)
    if not row:
        print("Flight not found."); return
    print(f"Flight {row[1]} | {row[7]} -> {row[10]} | {row[2]} to {row[3]} | Price {row[4]} | Status {row[6]}")
    meteo = weather.current(row[11], row[12])
    if meteo:
        print(f"Destination weather: {meteo['temperature']}°C, humidity {meteo['humidity']}%, wind {meteo['wind']} km/h")
    else:
        print("Weather service is currently unavailable; flight details and booking remain available.")

def user_menu(user):
    while True:
        print("\n1 Flights  2 Flight details/weather  3 Wallet balance  4 Top up  5 Buy ticket  6 My tickets  7 Transactions  8 Change password  0 Logout")
        choice = input("> ").strip()
        try:
            if choice == '1': show_flights()
            elif choice == '2': flight_details()
            elif choice == '3': print("Balance:", wallet.repo.balance(user['id']))
            elif choice == '4':
                print("New balance:", wallet.deposit(user['id'], input("Amount: ")))
            elif choice == '5':
                tracking, price = booking.buy(user['id'], int(input("Flight ID: ")))
                print(f"Ticket purchased. Tracking code: {tracking} | Paid: {price}")
            elif choice == '6':
                for t in tickets.for_user(user['id']): print(t)
            elif choice == '7':
                for t in tickets.transactions_for_user(user['id']): print(t)
            elif choice == '8':
                print("Password change is not enabled in this starter version.")
            elif choice == '0': break
            else: print("Invalid choice.")
        except (AppError, ValueError) as exc:
            print("Error:", exc)

def admin_menu(user):
    while True:
        print("\nADMIN: 1 Users  2 Airports  3 Add airport  4 Add flight  5 Flights  6 Cancel flight  7 Delete flight  0 Logout")
        choice = input("> ").strip()
        try:
            if choice == '1':
                for row in users.list_all(): print(row)
            elif choice == '2':
                for row in airports.list_all(): print(row)
            elif choice == '3':
                aid = admin.add_airport(input("Code: "),input("Name: "),input("City: "),input("Country: "),input("Latitude: "),input("Longitude: "))
                print("Airport created, id:", aid)
            elif choice == '4':
                print("Use ISO datetimes with timezone, e.g. 2027-01-15T10:00:00+03:30")
                fid = admin.add_flight(input("Flight number: "),int(input("Origin airport id: ")),int(input("Destination airport id: ")),input("Departure: "),input("Arrival: "),input("Price: "),input("Capacity: "))
                print("Flight created, id:", fid)
            elif choice == '5': show_flights()
            elif choice == '6': print("Updated rows:", flights.update_status(int(input("Flight ID: ")), 'cancelled'))
            elif choice == '7': print("Deleted rows:", flights.delete(int(input("Flight ID: "))))
            elif choice == '0': break
            else: print("Invalid choice.")
        except (AppError, ValueError, Exception) as exc:
            print("Error:", exc)

def run():
    while True:
        print("\nAIRLINE RESERVATION SYSTEM\n1 Register\n2 Login\n0 Exit")
        choice = input("> ").strip()
        try:
            if choice == '1':
                auth.register(input("Username: "),input("First name: "),input("Last name: "),input("Password: "))
                print("Registration successful.")
            elif choice == '2':
                user = auth.login(input("Username: "),input("Password: "))
                print("Welcome", user['first_name'])
                (admin_menu if user['role'] == 'admin' else user_menu)(user)
            elif choice == '0':
                break
        except (AppError, ValueError) as exc:
            print("Error:", exc)
        except Exception as exc:
            print("Operation failed:", exc)
