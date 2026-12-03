"""
CSV állományok kezelése szótárak (csv.DictReader / csv.DictWriter) segítségével.

- Minden típus külön fájlba kerül (cars.csv, stations.csv, sessions.csv).
- A fájlok első sora a mezők neveit tartalmazza.
- A kapcsolatokat a sessions.csv car_plate és station_id oszlopai (külső kulcsok)
  adják meg, amelyek a cars.csv plate, illetve a stations.csv id oszlopára
  (elsődleges kulcsok) hivatkoznak.
"""
import csv
import os
from datetime import datetime
from typing import Type, cast

from data.basic.model_dataclasses import Car, ChargingStation, ChargingSession, Dataset

CAR_FIELDS = ["plate", "type", "year", "automatic"]
STATION_FIELDS = ["id", "operator", "city", "address", "power_kw", "fast"]
SESSION_FIELDS = ["id", "car_plate", "station_id", "start_time", "kwh", "price"]


def _to_bool(value: str) -> bool:
    # Figyelem: bool("False") == True lenne, ezért szövegként kell vizsgálni!
    return str(value).strip().lower() in ("true", "1")


def _full_path(path: str, file_name: str, extension: str) -> str:
    return os.path.join(path, file_name + extension)


# ---------------------------------------------------------------- Car

def write_cars(cars: list[Car], path: str, file_name: str = "cars", extension: str = ".csv",
               heading: bool = True, delimiter: str = ";") -> None:
    file_name = file_name if file_name is not None else "cars"
    extension = extension if extension is not None else ".csv"
    os.makedirs(path, exist_ok=True)

    with open(_full_path(path, file_name, extension), "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CAR_FIELDS, delimiter=delimiter)
        if heading:
            writer.writeheader()
        for car in cars:
            writer.writerow(car.__dict__)


def read_cars(path: str, file_name: str = "cars", extension: str = ".csv",
              delimiter: str = ";") -> list[Car]:
    file_name = file_name if file_name is not None else "cars"
    extension = extension if extension is not None else ".csv"

    with open(_full_path(path, file_name, extension), "r", newline="", encoding="utf-8") as file:
        rows = csv.DictReader(file, delimiter=delimiter)
        return [Car(row["plate"], row["type"], int(row["year"]), _to_bool(row["automatic"]))
                for row in rows]


# ---------------------------------------------------------------- ChargingStation

def write_stations(stations: list[ChargingStation], path: str, file_name: str = "stations",
                   extension: str = ".csv", heading: bool = True, delimiter: str = ";") -> None:
    file_name = file_name if file_name is not None else "stations"
    extension = extension if extension is not None else ".csv"
    os.makedirs(path, exist_ok=True)

    with open(_full_path(path, file_name, extension), "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=STATION_FIELDS, delimiter=delimiter)
        if heading:
            writer.writeheader()
        for station in stations:
            writer.writerow(station.__dict__)


def read_stations(path: str, file_name: str = "stations", extension: str = ".csv",
                  delimiter: str = ";") -> list[ChargingStation]:
    file_name = file_name if file_name is not None else "stations"
    extension = extension if extension is not None else ".csv"

    with open(_full_path(path, file_name, extension), "r", newline="", encoding="utf-8") as file:
        rows = csv.DictReader(file, delimiter=delimiter)
        return [ChargingStation(row["id"], row["operator"], row["city"], row["address"],
                                int(row["power_kw"]), _to_bool(row["fast"]))
                for row in rows]


# ---------------------------------------------------------------- ChargingSession

def write_sessions(sessions: list[ChargingSession], path: str, file_name: str = "sessions",
                   extension: str = ".csv", heading: bool = True, delimiter: str = ";") -> None:
    file_name = file_name if file_name is not None else "sessions"
    extension = extension if extension is not None else ".csv"
    os.makedirs(path, exist_ok=True)

    with open(_full_path(path, file_name, extension), "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=SESSION_FIELDS, delimiter=delimiter)
        if heading:
            writer.writeheader()
        for session in sessions:
            row = dict(session.__dict__)
            # a dátumot szabványos (ISO 8601) szövegként írjuk ki
            row["start_time"] = session.start_time.isoformat(sep=" ")
            writer.writerow(row)


def read_sessions(path: str, file_name: str = "sessions", extension: str = ".csv",
                  delimiter: str = ";") -> list[ChargingSession]:
    file_name = file_name if file_name is not None else "sessions"
    extension = extension if extension is not None else ".csv"

    with open(_full_path(path, file_name, extension), "r", newline="", encoding="utf-8") as file:
        rows = csv.DictReader(file, delimiter=delimiter)
        return [ChargingSession(row["id"], row["car_plate"], row["station_id"],
                                datetime.fromisoformat(row["start_time"]),
                                float(row["kwh"]), int(row["price"]))
                for row in rows]


# ---------------------------------------------------------------- közvetítő függvények

def read(entity_type: Type[object], path: str, file_name: str = None, extension: str = None,
         delimiter: str = ";") -> list[object]:
    if entity_type == Car:
        return read_cars(path, file_name=file_name, extension=extension, delimiter=delimiter)
    elif entity_type == ChargingStation:
        return read_stations(path, file_name=file_name, extension=extension, delimiter=delimiter)
    elif entity_type == ChargingSession:
        return read_sessions(path, file_name=file_name, extension=extension, delimiter=delimiter)
    else:
        raise RuntimeError("Unknown type of entity")


def write(entities: list[object], path: str, file_name: str = None, extension: str = None,
          heading: bool = True, delimiter: str = ";") -> None:
    if len(entities) == 0:
        raise RuntimeError("Empty list, the type of entity cannot be determined")

    if isinstance(entities[0], Car):
        write_cars([cast(Car, e) for e in entities], path, file_name=file_name,
                   extension=extension, heading=heading, delimiter=delimiter)
    elif isinstance(entities[0], ChargingStation):
        write_stations([cast(ChargingStation, e) for e in entities], path, file_name=file_name,
                       extension=extension, heading=heading, delimiter=delimiter)
    elif isinstance(entities[0], ChargingSession):
        write_sessions([cast(ChargingSession, e) for e in entities], path, file_name=file_name,
                       extension=extension, heading=heading, delimiter=delimiter)
    else:
        raise RuntimeError("Unknown type of entity")


# ---------------------------------------------------------------- teljes adathalmaz

def write_dataset(dataset: Dataset, path: str, delimiter: str = ";") -> None:
    write(dataset.cars, path, delimiter=delimiter)
    write(dataset.stations, path, delimiter=delimiter)
    write(dataset.sessions, path, delimiter=delimiter)


def read_dataset(path: str, delimiter: str = ";") -> Dataset:
    return Dataset(
        cast(list[Car], read(Car, path, delimiter=delimiter)),
        cast(list[ChargingStation], read(ChargingStation, path, delimiter=delimiter)),
        cast(list[ChargingSession], read(ChargingSession, path, delimiter=delimiter)))


if __name__ == "__main__":
    from data.basic.generator import generate_dataset

    write_dataset(generate_dataset(5), "output/csv")
    for car in read_cars("output/csv"):
        print(car)
