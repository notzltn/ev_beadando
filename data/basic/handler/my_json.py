"""
JSON dokumentumok kezelése a json modul segítségével.

- Minden típus külön fájlba kerül (cars.json, stations.json, sessions.json).
- Minden fájl egyetlen listát tartalmaz, melynek elemei a rekordokat leíró
  dokumentumok (JSON objektumok).
- A dátumokat ISO 8601 formátumú szövegként tároljuk, mert a JSON-nak nincs
  saját dátum típusa.
"""
import json
import os
from datetime import datetime
from typing import Type, cast

from data.basic.model_dataclasses import Car, ChargingStation, ChargingSession, Dataset


def _full_path(path: str, file_name: str, extension: str) -> str:
    return os.path.join(path, file_name + extension)


def _dump(documents: list[dict], full_path: str, pretty: bool) -> None:
    with open(full_path, "w", encoding="utf-8") as file:
        # ensure_ascii=False: az ékezetes betűk olvashatóan kerülnek a fájlba
        json.dump(documents, file, indent=2 if pretty else None, ensure_ascii=False)


def _load(full_path: str) -> list[dict]:
    with open(full_path, "r", encoding="utf-8") as file:
        return json.load(file)


# ---------------------------------------------------------------- Car

def write_cars(cars: list[Car], path: str, file_name: str = "cars", extension: str = ".json",
               pretty: bool = True) -> None:
    file_name = file_name if file_name is not None else "cars"
    extension = extension if extension is not None else ".json"
    os.makedirs(path, exist_ok=True)

    _dump([car.__dict__ for car in cars], _full_path(path, file_name, extension), pretty)


def read_cars(path: str, file_name: str = "cars", extension: str = ".json") -> list[Car]:
    file_name = file_name if file_name is not None else "cars"
    extension = extension if extension is not None else ".json"

    return [Car(doc["plate"], doc["type"], int(doc["year"]), bool(doc["automatic"]))
            for doc in _load(_full_path(path, file_name, extension))]


# ---------------------------------------------------------------- ChargingStation

def write_stations(stations: list[ChargingStation], path: str, file_name: str = "stations",
                   extension: str = ".json", pretty: bool = True) -> None:
    file_name = file_name if file_name is not None else "stations"
    extension = extension if extension is not None else ".json"
    os.makedirs(path, exist_ok=True)

    _dump([station.__dict__ for station in stations], _full_path(path, file_name, extension), pretty)


def read_stations(path: str, file_name: str = "stations",
                  extension: str = ".json") -> list[ChargingStation]:
    file_name = file_name if file_name is not None else "stations"
    extension = extension if extension is not None else ".json"

    return [ChargingStation(doc["id"], doc["operator"], doc["city"], doc["address"],
                            int(doc["power_kw"]), bool(doc["fast"]))
            for doc in _load(_full_path(path, file_name, extension))]


# ---------------------------------------------------------------- ChargingSession

def write_sessions(sessions: list[ChargingSession], path: str, file_name: str = "sessions",
                   extension: str = ".json", pretty: bool = True) -> None:
    file_name = file_name if file_name is not None else "sessions"
    extension = extension if extension is not None else ".json"
    os.makedirs(path, exist_ok=True)

    documents = []
    for session in sessions:
        document = dict(session.__dict__)
        document["start_time"] = session.start_time.isoformat(sep=" ")
        documents.append(document)

    _dump(documents, _full_path(path, file_name, extension), pretty)


def read_sessions(path: str, file_name: str = "sessions",
                  extension: str = ".json") -> list[ChargingSession]:
    file_name = file_name if file_name is not None else "sessions"
    extension = extension if extension is not None else ".json"

    return [ChargingSession(doc["id"], doc["car_plate"], doc["station_id"],
                            datetime.fromisoformat(doc["start_time"]),
                            float(doc["kwh"]), int(doc["price"]))
            for doc in _load(_full_path(path, file_name, extension))]


# ---------------------------------------------------------------- közvetítő függvények

def read(entity_type: Type[object], path: str, file_name: str = None,
         extension: str = None) -> list[object]:
    if entity_type == Car:
        return read_cars(path, file_name=file_name, extension=extension)
    elif entity_type == ChargingStation:
        return read_stations(path, file_name=file_name, extension=extension)
    elif entity_type == ChargingSession:
        return read_sessions(path, file_name=file_name, extension=extension)
    else:
        raise RuntimeError("Unknown type of entity")


def write(entities: list[object], path: str, file_name: str = None, extension: str = None,
          pretty: bool = True) -> None:
    if len(entities) == 0:
        raise RuntimeError("Empty list, the type of entity cannot be determined")

    if isinstance(entities[0], Car):
        write_cars([cast(Car, e) for e in entities], path, file_name=file_name,
                   extension=extension, pretty=pretty)
    elif isinstance(entities[0], ChargingStation):
        write_stations([cast(ChargingStation, e) for e in entities], path, file_name=file_name,
                       extension=extension, pretty=pretty)
    elif isinstance(entities[0], ChargingSession):
        write_sessions([cast(ChargingSession, e) for e in entities], path, file_name=file_name,
                       extension=extension, pretty=pretty)
    else:
        raise RuntimeError("Unknown type of entity")


# ---------------------------------------------------------------- teljes adathalmaz

def write_dataset(dataset: Dataset, path: str, pretty: bool = True) -> None:
    write(dataset.cars, path, pretty=pretty)
    write(dataset.stations, path, pretty=pretty)
    write(dataset.sessions, path, pretty=pretty)


def read_dataset(path: str) -> Dataset:
    return Dataset(
        cast(list[Car], read(Car, path)),
        cast(list[ChargingStation], read(ChargingStation, path)),
        cast(list[ChargingSession], read(ChargingSession, path)))


if __name__ == "__main__":
    from data.basic.generator import generate_dataset

    write_dataset(generate_dataset(5), "output/json")
    for session in read_sessions("output/json"):
        print(session)
