"""
Oracle adatbázis kezelése az oracledb csomag segítségével (kari szerver).

Séma:
    cars               (plate PK)
    stations           (id PK)
    charging_sessions  (id PK,
                        car_plate  FK -> cars(plate),
                        station_id FK -> stations(id))

A charging_sessions tábla kapcsolótábla: ezen keresztül valósul meg a
cars és a stations táblák közötti N:M kapcsolat.

Az oracledb alapértelmezetten "thin" módban fut, ehhez nem kell Oracle Instant Client.
"""
from typing import Type, cast

import oracledb
from oracledb import Connection

from data.basic.model_dataclasses import Car, ChargingStation, ChargingSession, Dataset

DEFAULT_DSN = "codd.inf.unideb.hu:1521/ora21cp.inf.unideb.hu"


def connect(user: str, password: str, dsn: str = DEFAULT_DSN) -> Connection:
    return oracledb.connect(user=user, password=password, dsn=dsn)


def _drop_table(cursor, table_name: str) -> None:
    try:
        # CASCADE CONSTRAINTS: a táblára hivatkozó külső kulcsokat is eldobja
        cursor.execute(f"DROP TABLE {table_name} CASCADE CONSTRAINTS PURGE")
    except oracledb.DatabaseError as e:
        error_obj, = e.args
        if error_obj.code != 942:   # ORA-00942: table or view does not exist
            raise


# ---------------------------------------------------------------- táblák létrehozása

def _create_cars_table(cursor, table_name: str) -> None:
    cursor.execute(f"""
        CREATE TABLE {table_name} (
            plate      VARCHAR2(20) NOT NULL,
            type       VARCHAR2(50 CHAR),
            year       NUMBER(4),
            automatic  NUMBER(1),
            CONSTRAINT pk_{table_name} PRIMARY KEY (plate)
        )""")


def _create_stations_table(cursor, table_name: str) -> None:
    cursor.execute(f"""
        CREATE TABLE {table_name} (
            id         VARCHAR2(8) NOT NULL,
            operator   VARCHAR2(50 CHAR),
            city       VARCHAR2(60 CHAR),
            address    VARCHAR2(120 CHAR),
            power_kw   NUMBER(4),
            fast       NUMBER(1),
            CONSTRAINT pk_{table_name} PRIMARY KEY (id)
        )""")


def _create_sessions_table(cursor, table_name: str, cars_table: str, stations_table: str) -> None:
    cursor.execute(f"""
        CREATE TABLE {table_name} (
            id          VARCHAR2(8) NOT NULL,
            car_plate   VARCHAR2(20) NOT NULL,
            station_id  VARCHAR2(8) NOT NULL,
            start_time  DATE,
            kwh         NUMBER(6, 2),
            price       NUMBER(8),
            CONSTRAINT pk_{table_name} PRIMARY KEY (id),
            CONSTRAINT fk_{table_name}_car FOREIGN KEY (car_plate)
                REFERENCES {cars_table} (plate),
            CONSTRAINT fk_{table_name}_station FOREIGN KEY (station_id)
                REFERENCES {stations_table} (id)
        )""")


def create_tables(connection: Connection, cars_table: str = "cars",
                  stations_table: str = "stations",
                  sessions_table: str = "charging_sessions") -> None:
    """
    Mindhárom tábla (újra)létrehozása az elsődleges és külső kulcsokkal együtt.
    A meglévő táblákat előbb eldobja (a hivatkozó táblát kezdve).
    """
    cursor = connection.cursor()
    _drop_table(cursor, sessions_table)
    _drop_table(cursor, stations_table)
    _drop_table(cursor, cars_table)

    _create_cars_table(cursor, cars_table)
    _create_stations_table(cursor, stations_table)
    _create_sessions_table(cursor, sessions_table, cars_table, stations_table)
    connection.commit()
    cursor.close()


# ---------------------------------------------------------------- Car

def write_cars(cars: list[Car], connection: Connection, table_name: str = "cars",
               create: bool = True) -> None:
    """
    create=True esetén a tábla újra létrejön. Ha a teljes adathalmazt írjuk,
    használd inkább a write_dataset() függvényt, mert az a kapcsolatokat is létrehozza.
    """
    table_name = table_name if table_name is not None else "cars"
    cursor = connection.cursor()
    if create:
        _drop_table(cursor, table_name)
        _create_cars_table(cursor, table_name)

    cursor.executemany(
        f"INSERT INTO {table_name} (plate, type, year, automatic) VALUES (:1, :2, :3, :4)",
        [(car.plate, car.type, car.year, int(car.automatic)) for car in cars])
    connection.commit()
    cursor.close()


def read_cars(connection: Connection, table_name: str = "cars") -> list[Car]:
    table_name = table_name if table_name is not None else "cars"
    cursor = connection.cursor()
    cursor.execute(f"SELECT plate, type, year, automatic FROM {table_name} ORDER BY plate")
    result = [Car(row[0], row[1], int(row[2]), bool(row[3])) for row in cursor.fetchall()]
    cursor.close()
    return result


# ---------------------------------------------------------------- ChargingStation

def write_stations(stations: list[ChargingStation], connection: Connection,
                   table_name: str = "stations", create: bool = True) -> None:
    table_name = table_name if table_name is not None else "stations"
    cursor = connection.cursor()
    if create:
        _drop_table(cursor, table_name)
        _create_stations_table(cursor, table_name)

    cursor.executemany(
        f"INSERT INTO {table_name} (id, operator, city, address, power_kw, fast) "
        f"VALUES (:1, :2, :3, :4, :5, :6)",
        [(s.id, s.operator, s.city, s.address, s.power_kw, int(s.fast)) for s in stations])
    connection.commit()
    cursor.close()


def read_stations(connection: Connection, table_name: str = "stations") -> list[ChargingStation]:
    table_name = table_name if table_name is not None else "stations"
    cursor = connection.cursor()
    cursor.execute(f"SELECT id, operator, city, address, power_kw, fast "
                   f"FROM {table_name} ORDER BY id")
    result = [ChargingStation(row[0], row[1], row[2], row[3], int(row[4]), bool(row[5]))
              for row in cursor.fetchall()]
    cursor.close()
    return result


# ---------------------------------------------------------------- ChargingSession

def write_sessions(sessions: list[ChargingSession], connection: Connection,
                   table_name: str = "charging_sessions", create: bool = True,
                   cars_table: str = "cars", stations_table: str = "stations") -> None:
    """
    create=True esetén a tábla újra létrejön, a külső kulcsok a cars_table és
    stations_table táblákra hivatkoznak (ezeknek léteznie kell, és tartalmazniuk
    kell a hivatkozott rekordokat).
    """
    table_name = table_name if table_name is not None else "charging_sessions"
    cursor = connection.cursor()
    if create:
        _drop_table(cursor, table_name)
        _create_sessions_table(cursor, table_name, cars_table, stations_table)

    cursor.executemany(
        f"INSERT INTO {table_name} (id, car_plate, station_id, start_time, kwh, price) "
        f"VALUES (:1, :2, :3, :4, :5, :6)",
        [(s.id, s.car_plate, s.station_id, s.start_time, s.kwh, s.price) for s in sessions])
    connection.commit()
    cursor.close()


def read_sessions(connection: Connection,
                  table_name: str = "charging_sessions") -> list[ChargingSession]:
    table_name = table_name if table_name is not None else "charging_sessions"
    cursor = connection.cursor()
    cursor.execute(f"SELECT id, car_plate, station_id, start_time, kwh, price "
                   f"FROM {table_name} ORDER BY id")
    result = [ChargingSession(row[0], row[1], row[2], row[3], float(row[4]), int(row[5]))
              for row in cursor.fetchall()]
    cursor.close()
    return result


# ---------------------------------------------------------------- közvetítő függvények

def read(entity_type: Type[object], connection: Connection,
         table_name: str = None) -> list[object]:
    if entity_type == Car:
        return read_cars(connection, table_name=table_name)
    elif entity_type == ChargingStation:
        return read_stations(connection, table_name=table_name)
    elif entity_type == ChargingSession:
        return read_sessions(connection, table_name=table_name)
    else:
        raise RuntimeError("Unknown type of entity")


def write(entities: list[object], connection: Connection, table_name: str = None,
          create: bool = True) -> None:
    if len(entities) == 0:
        raise RuntimeError("Empty list, the type of entity cannot be determined")

    if isinstance(entities[0], Car):
        write_cars([cast(Car, e) for e in entities], connection,
                   table_name=table_name, create=create)
    elif isinstance(entities[0], ChargingStation):
        write_stations([cast(ChargingStation, e) for e in entities], connection,
                       table_name=table_name, create=create)
    elif isinstance(entities[0], ChargingSession):
        write_sessions([cast(ChargingSession, e) for e in entities], connection,
                       table_name=table_name, create=create)
    else:
        raise RuntimeError("Unknown type of entity")


# ---------------------------------------------------------------- teljes adathalmaz

def write_dataset(dataset: Dataset, connection: Connection) -> None:
    """Létrehozza a táblákat a kapcsolatokkal, majd a megfelelő sorrendben feltölti őket."""
    create_tables(connection)
    # előbb a hivatkozott táblák, utána a hivatkozó (külső kulcsos) tábla
    write(dataset.cars, connection, create=False)
    write(dataset.stations, connection, create=False)
    write(dataset.sessions, connection, create=False)


def read_dataset(connection: Connection) -> Dataset:
    return Dataset(
        cast(list[Car], read(Car, connection)),
        cast(list[ChargingStation], read(ChargingStation, connection)),
        cast(list[ChargingSession], read(ChargingSession, connection)))


def station_statistics(connection: Connection) -> list[tuple]:
    """
    A kapcsolatok bemutatása: a töltések összesítése állomásonként (JOIN a két tábla között).
    Visszaad: (állomás azonosító, város, üzemeltető, töltések száma, összes kWh, összes bevétel)
    """
    cursor = connection.cursor()
    cursor.execute("""
        SELECT st.id, st.city, st.operator,
               COUNT(cs.id), NVL(SUM(cs.kwh), 0), NVL(SUM(cs.price), 0)
        FROM stations st
        LEFT JOIN charging_sessions cs ON cs.station_id = st.id
        GROUP BY st.id, st.city, st.operator
        ORDER BY COUNT(cs.id) DESC, st.id""")
    result = cursor.fetchall()
    cursor.close()
    return result


if __name__ == "__main__":
    import getpass
    from data.basic.generator import generate_dataset

    con = connect(input("Oracle felhasználónév: "), getpass.getpass("Jelszó: "))
    write_dataset(generate_dataset(10), con)
    for station in read_stations(con):
        print(station)
    con.close()
