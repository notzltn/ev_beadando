"""
Az adathalmaz típusai.

Kapcsolatok:
    Car  N ---- M  ChargingStation
    A kapcsolatot a ChargingSession (töltési alkalom) típus valósítja meg,
    amely két külső kulcsot tartalmaz:
        - car_plate  -> Car.plate        (elsődleges kulcs)
        - station_id -> ChargingStation.id (elsődleges kulcs)

    Egy autó sok állomáson tölthet, és egy állomáson sok autó tölthet,
    így a Car és a ChargingStation között N:M kapcsolat van.
"""
from dataclasses import dataclass, field
from datetime import datetime


# Az órai Car típus (változatlan mezőkkel).
# unsafe_hash=True: a hash az elsődleges kulcsból (plate) számolódik,
# így az objektumok halmazba / szótárkulcsnak is tehetők.
# order=True: az objektumok rendezhetők (a kulcs szerint).
@dataclass(unsafe_hash=True, order=True)
class Car:
    plate: str = field(hash=True)
    type: str = field(repr=True, compare=False, hash=False)
    year: int = field(repr=True, compare=False, hash=False)
    automatic: bool = field(default=True, repr=True, compare=False, hash=False)


# Saját típus: elektromos töltőállomás.
@dataclass(unsafe_hash=True, order=True)
class ChargingStation:
    id: str = field(hash=True)
    operator: str = field(repr=True, compare=False, hash=False)
    city: str = field(repr=True, compare=False, hash=False)
    address: str = field(repr=True, compare=False, hash=False)
    power_kw: int = field(repr=True, compare=False, hash=False)
    fast: bool = field(default=False, repr=True, compare=False, hash=False)


# Saját típus: egy töltési alkalom (kapcsolótípus a Car és a ChargingStation között).
@dataclass(unsafe_hash=True, order=True)
class ChargingSession:
    id: str = field(hash=True)
    car_plate: str = field(repr=True, compare=False, hash=False)      # FK -> Car.plate
    station_id: str = field(repr=True, compare=False, hash=False)     # FK -> ChargingStation.id
    start_time: datetime = field(repr=True, compare=False, hash=False)
    kwh: float = field(repr=True, compare=False, hash=False)
    price: int = field(repr=True, compare=False, hash=False)          # forintban


# A teljes adathalmaz egyben (a generate_dataset() ezt adja vissza).
@dataclass
class Dataset:
    cars: list[Car]
    stations: list[ChargingStation]
    sessions: list[ChargingSession]


if __name__ == "__main__":
    car = Car("ABC-123", "Tesla", 2021, True)
    station = ChargingStation("S-000001", "Ionity", "Debrecen", "Fő utca 1.", 350, True)
    session = ChargingSession("C-000001", car.plate, station.id,
                              datetime(2026, 11, 28, 18, 30), 42.5, 9350)
    print(car)
    print(station)
    print(session)
    print(car == Car("ABC-123", "Más típus", 1999, False))  # True: csak a kulcs számít
