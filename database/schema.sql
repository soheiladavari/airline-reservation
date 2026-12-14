create table users(
    id serial primary key,
    user_name varchar(50) not null unique,
    first_name varchar(50),
    last_name varchar(50),
    password_hash varchar(255),
    role varchar(20) not null,
    credit numeric(12,2) default 0,
    created_at timestamp DEFAULT current_timestamp


);


create table airports(
    id serial primary key,
    code varchar(10) UNIQUE,
    name varchar (50) not null, 
    city varchar (50),
    country varchar (50),
    latitude decimal,
    longitude decimal


);

create table flights(
    id int primary key,
    flight_number varchar(20) not null,
    origin_airport_id int REFERENCES airports(id),
    destination_airport_id int REFERENCES airports(id),
    departure_time timestamp,
    arrival_time timestamp,
    price numeric,
    capacity int,
    status varchar(20)

);

create table tickets(
    id serial primary key,
    user_id int REFERENCES users(id),
    flight_id int REFERENCES flights(id), 
    tracking_code varchar(50)  UNIQUE,
    purchase_price numeric,
    purchase_at timestamp DEFAULT current_timestamp,
    status varchar(20)


);

create table transactions(
    id serial primary key,
    user_id int REFERENCES users(id),
    amount numeric,
    transaction_type varchar(30),
    status varchar(20),
    created_at timestamp DEFAULT current_timestamp,
    description varchar(255)


);
