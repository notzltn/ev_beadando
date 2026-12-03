"""
Adatok generálása a Faker API (és a faker_vehicle community provider) segítségével.

Minden típushoz tartozik egy változatosan paraméterezhető generátor:
    - generate_cars()
    - generate_stations()
    - generate_sessions()

A teljes, összefüggő adathalmazt a generate_dataset(n) állítja elő,
amely egyetlen paramétert kap: a generálandó lista méretét.
"""
import random
from datetime import date

from faker import Faker
from faker_vehicle import VehicleProvider

from data.basic.model_dataclasses import Car, ChargingStation, ChargingSession, Dataset

# Töltőállomás-üzemeltetők (alapértelmezett lista)
DEFAULT_OPERATORS = ["MOL Plugee", "Ionity", "Tesla Supercharger",
                     "E.ON Drive", "Shell Recharge", "Elmű"]

# Szabványos töltési teljesítmények (kW)
AC_POWERS = [11, 22]                 # lassú (váltóáramú) töltők
DC_POWERS = [50, 100, 150, 350]      # gyors (egyenáramú) töltők
FAST_LIMIT_KW = 50                   # ettől a teljesítménytől számít gyorstöltőnek


def generate_cars(n: int, automatic_ratio: float = 0.9, locale: str = "hu_HU",
                  unique: bool = True, min_year: int = 2010,
                  max_year: int = date.today().year) -> list[Car]:
    """
    n darab autót generál.

    :param n: a generálandó autók száma
    :param automatic_ratio: az automata váltós autók aránya (0..1)
    :param locale: a rendszámok területi beállítása (pl. hu_HU, de_DE, en_US)
    :param unique: True esetén minden rendszám különböző (elsődleges kulcs!)
    :param min_year: a legkorábbi évjárat
    :param max_year: a legkésőbbi évjárat
    """
    assert n > 0
    assert 0 <= automatic_ratio <= 1
    assert 1950 <= min_year <= max_year <= date.today().year

    fake_plate = Faker(locale)
    if unique:
        fake_plate = fake_plate.unique

    fake_type = Faker()
    fake_type.add_provider(VehicleProvider)

    cars = []
    for _ in range(n):
        automatic = random.random() < automatic_ratio
        cars.append(Car(
            fake_plate.license_plate(),
            fake_type.vehicle_make(),
            random.randint(min_year, max_year),
            automatic))

    return cars


def generate_stations(n: int, locale: str = "hu_HU", fast_ratio: float = 0.5,
                      operators: list[str] = None, city: str = None,
                      min_power: int = 11, max_power: int = 350) -> list[ChargingStation]:
    """
    n darab töltőállomást generál.

    :param n: a generálandó állomások száma
    :param locale: a városok és címek területi beállítása
    :param fast_ratio: a gyorstöltők (>= 50 kW) aránya (0..1)
    :param operators: a választható üzemeltetők listája (None: alapértelmezett lista)
    :param city: ha meg van adva, minden állomás ebben a városban lesz
    :param min_power: a legkisebb megengedett teljesítmény (kW)
    :param max_power: a legnagyobb megengedett teljesítmény (kW)
    """
    assert n > 0
    assert 0 <= fast_ratio <= 1
    assert 0 < min_power <= max_power
    operators = operators if operators is not None else DEFAULT_OPERATORS
    assert len(operators) > 0

    ac_powers = [p for p in AC_POWERS if min_power <= p <= max_power]
    dc_powers = [p for p in DC_POWERS if min_power <= p <= max_power]
    assert len(ac_powers) + len(dc_powers) > 0, "Nincs a határok közé eső teljesítmény"

    fake = Faker(locale)

    stations = []
    for i in range(n):
        want_fast = random.random() < fast_ratio
        # ha a kívánt kategóriában nincs megengedett teljesítmény, a másikból választunk
        powers = dc_powers if (want_fast and dc_powers) or not ac_powers else ac_powers
        power = random.choice(powers)

        stations.append(ChargingStation(
            "S-" + str(i + 1).zfill(6),
            random.choice(operators),
            city if city is not None else fake.city(),
            fake.street_address(),
            power,
            power >= FAST_LIMIT_KW))

    return stations


def generate_sessions(n: int, cars: list[Car], stations: list[ChargingStation],
                      days: int = 365, min_kwh: float = 5.0, max_kwh: float = 80.0,
                      ac_price: tuple[int, int] = (110, 160),
                      dc_price: tuple[int, int] = (170, 260)) -> list[ChargingSession]:
    """
    n darab töltési alkalmat generál a megadott autók és állomások között.
    Ez a típus valósítja meg a Car és a ChargingStation közötti N:M kapcsolatot.

    :param n: a generálandó töltések száma
    :param cars: az autók listája (ezek rendszámai lesznek a külső kulcsok)
    :param stations: az állomások listája (ezek azonosítói lesznek a külső kulcsok)
    :param days: hány napra visszamenőleg generáljon időpontokat
    :param min_kwh: a legkisebb töltött energiamennyiség (kWh)
    :param max_kwh: a legnagyobb töltött energiamennyiség (kWh)
    :param ac_price: lassú töltés egységára (Ft/kWh), (min, max)
    :param dc_price: gyorstöltés egységára (Ft/kWh), (min, max)
    """
    assert n > 0
    assert len(cars) > 0 and len(stations) > 0
    assert days > 0
    assert 0 < min_kwh <= max_kwh
    assert 0 < ac_price[0] <= ac_price[1]
    assert 0 < dc_price[0] <= dc_price[1]

    fake = Faker()

    sessions = []
    for i in range(n):
        car = random.choice(cars)
        station = random.choice(stations)
        kwh = round(random.uniform(min_kwh, max_kwh), 2)
        unit_price = random.randint(*(dc_price if station.fast else ac_price))
        start = fake.date_time_between(start_date=f"-{days}d", end_date="now")

        sessions.append(ChargingSession(
            "C-" + str(i + 1).zfill(6),
            car.plate,
            station.id,
            start.replace(second=0, microsecond=0),
            kwh,
            round(kwh * unit_price)))

    return sessions


def generate_dataset(n: int) -> Dataset:
    """
    A teljes, összefüggő adathalmaz generálása egyetlen paraméterrel.

    :param n: a generálandó lista mérete (az autók száma);
              az állomásokból n // 2 (legalább 1), a töltésekből 3 * n készül
    """
    assert n > 0

    cars = generate_cars(n)
    stations = generate_stations(max(1, n // 2))
    sessions = generate_sessions(3 * n, cars, stations)
    return Dataset(cars, stations, sessions)


if __name__ == "__main__":
    for car in generate_cars(3, locale="de_DE", min_year=2018):
        print(car)
    for station in generate_stations(3, fast_ratio=1, city="Debrecen"):
        print(station)

    dataset = generate_dataset(4)
    print(len(dataset.cars), len(dataset.stations), len(dataset.sessions))
    for session in dataset.sessions[:3]:
        print(session)
