"""
XLSX munkafüzetek kezelése az openpyxl csomag segítségével.

- Minden típus külön munkalapra kerül (cars, stations, sessions).
- A munkalapok első sora a mezők neveit tartalmazza.
- A teljes adathalmaz egyetlen .xlsx fájlba kerül (write_dataset / read_dataset).
"""
import os
from datetime import datetime
from typing import Type, cast

import openpyxl
from openpyxl.workbook import Workbook

from data.basic.model_dataclasses import Car, ChargingStation, ChargingSession, Dataset

CAR_FIELDS = ["plate", "type", "year", "automatic"]
STATION_FIELDS = ["id", "operator", "city", "address", "power_kw", "fast"]
SESSION_FIELDS = ["id", "car_plate", "station_id", "start_time", "kwh", "price"]


def _to_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("true", "1")


def _to_datetime(value: object) -> datetime:
    # az openpyxl a dátumot datetime-ként adja vissza, de ha valaki kézzel
    # szövegként írta be, azt is kezeljük
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value))


def _write_sheet(workbook: Workbook, sheet_name: str, field_names: list[str],
                 rows: list[list[object]], heading: bool) -> None:
    sheet = workbook.create_sheet(sheet_name)

    if heading:
        for col in range(len(field_names)):
            sheet.cell(row=1, column=col + 1, value=field_names[col])

    offset = 2 if heading else 1
    for row in range(len(rows)):
        for col in range(len(rows[row])):
            sheet.cell(row=row + offset, column=col + 1, value=rows[row][col])


def _read_sheet(workbook: Workbook, sheet_name: str, heading: bool) -> list[tuple]:
    sheet = workbook[sheet_name]
    rows = []
    for row in sheet.iter_rows(min_row=2 if heading else 1, values_only=True):
        if row[0] is None:      # az első üres sornál vége az adatoknak
            break
        rows.append(row)
    return rows


# ---------------------------------------------------------------- Car

def write_cars(cars: list[Car], workbook: Workbook, sheet_name: str = "cars",
               heading: bool = True) -> None:
    sheet_name = sheet_name if sheet_name is not None else "cars"
    _write_sheet(workbook, sheet_name, CAR_FIELDS,
                 [[car.plate, car.type, car.year, car.automatic] for car in cars], heading)


def read_cars(workbook: Workbook, sheet_name: str = "cars", heading: bool = True) -> list[Car]:
    sheet_name = sheet_name if sheet_name is not None else "cars"
    return [Car(str(row[0]), str(row[1]), int(row[2]), _to_bool(row[3]))
            for row in _read_sheet(workbook, sheet_name, heading)]


# ---------------------------------------------------------------- ChargingStation

def write_stations(stations: list[ChargingStation], workbook: Workbook,
                   sheet_name: str = "stations", heading: bool = True) -> None:
    sheet_name = sheet_name if sheet_name is not None else "stations"
    _write_sheet(workbook, sheet_name, STATION_FIELDS,
                 [[s.id, s.operator, s.city, s.address, s.power_kw, s.fast] for s in stations],
                 heading)


def read_stations(workbook: Workbook, sheet_name: str = "stations",
                  heading: bool = True) -> list[ChargingStation]:
    sheet_name = sheet_name if sheet_name is not None else "stations"
    return [ChargingStation(str(row[0]), str(row[1]), str(row[2]), str(row[3]),
                            int(row[4]), _to_bool(row[5]))
            for row in _read_sheet(workbook, sheet_name, heading)]


# ---------------------------------------------------------------- ChargingSession

def write_sessions(sessions: list[ChargingSession], workbook: Workbook,
                   sheet_name: str = "sessions", heading: bool = True) -> None:
    sheet_name = sheet_name if sheet_name is not None else "sessions"
    _write_sheet(workbook, sheet_name, SESSION_FIELDS,
                 [[s.id, s.car_plate, s.station_id, s.start_time, s.kwh, s.price]
                  for s in sessions], heading)


def read_sessions(workbook: Workbook, sheet_name: str = "sessions",
                  heading: bool = True) -> list[ChargingSession]:
    sheet_name = sheet_name if sheet_name is not None else "sessions"
    return [ChargingSession(str(row[0]), str(row[1]), str(row[2]), _to_datetime(row[3]),
                            float(row[4]), int(row[5]))
            for row in _read_sheet(workbook, sheet_name, heading)]


# ---------------------------------------------------------------- közvetítő függvények

def read(entity_type: Type[object], workbook: Workbook, sheet_name: str = None,
         heading: bool = True) -> list[object]:
    if entity_type == Car:
        return read_cars(workbook, sheet_name=sheet_name, heading=heading)
    elif entity_type == ChargingStation:
        return read_stations(workbook, sheet_name=sheet_name, heading=heading)
    elif entity_type == ChargingSession:
        return read_sessions(workbook, sheet_name=sheet_name, heading=heading)
    else:
        raise RuntimeError("Unknown type of entity")


def write(entities: list[object], workbook: Workbook, sheet_name: str = None,
          heading: bool = True) -> None:
    if len(entities) == 0:
        raise RuntimeError("Empty list, the type of entity cannot be determined")

    if isinstance(entities[0], Car):
        write_cars([cast(Car, e) for e in entities], workbook,
                   sheet_name=sheet_name, heading=heading)
    elif isinstance(entities[0], ChargingStation):
        write_stations([cast(ChargingStation, e) for e in entities], workbook,
                       sheet_name=sheet_name, heading=heading)
    elif isinstance(entities[0], ChargingSession):
        write_sessions([cast(ChargingSession, e) for e in entities], workbook,
                       sheet_name=sheet_name, heading=heading)
    else:
        raise RuntimeError("Unknown type of entity")


# ---------------------------------------------------------------- teljes adathalmaz

def write_dataset(dataset: Dataset, path: str, file_name: str = "dataset.xlsx") -> None:
    os.makedirs(path, exist_ok=True)

    workbook = Workbook()
    workbook.remove(workbook.active)    # az üres, alapértelmezett "Sheet" munkalap törlése
    write(dataset.cars, workbook)
    write(dataset.stations, workbook)
    write(dataset.sessions, workbook)
    workbook.save(os.path.join(path, file_name))


def read_dataset(path: str, file_name: str = "dataset.xlsx") -> Dataset:
    workbook = openpyxl.load_workbook(os.path.join(path, file_name))
    return Dataset(
        cast(list[Car], read(Car, workbook)),
        cast(list[ChargingStation], read(ChargingStation, workbook)),
        cast(list[ChargingSession], read(ChargingSession, workbook)))


if __name__ == "__main__":
    from data.basic.generator import generate_dataset

    write_dataset(generate_dataset(5), "output/xlsx")
    for station in read_dataset("output/xlsx").stations:
        print(station)
