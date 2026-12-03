"""
Beadandó projekt – Elektromos autók töltése
Adatkezelő programok fejlesztése

Futtatás (a projekt gyökérmappájából):
    python main.py                 -> 20 autós adathalmaz, CSV + JSON + XLSX
    python main.py -n 100          -> 100 autós adathalmaz
    python main.py --oracle        -> a fentiek + Oracle adatbázis
"""
import argparse
import getpass
import os
from dataclasses import astuple

from data.basic.generator import generate_dataset
from data.basic.handler import csv_dict, my_json, xlsx
from data.basic.model_dataclasses import Dataset


def same_dataset(a: Dataset, b: Dataset) -> bool:
    """Két adathalmaz minden mezője megegyezik-e (a sorrendtől függetlenül)."""
    def rows(items: list) -> list[tuple]:
        return sorted(astuple(item) for item in items)

    return (rows(a.cars) == rows(b.cars)
            and rows(a.stations) == rows(b.stations)
            and rows(a.sessions) == rows(b.sessions))


def print_summary(dataset: Dataset, sample: int = 3) -> None:
    print(f"  Autók: {len(dataset.cars)}, állomások: {len(dataset.stations)}, "
          f"töltések: {len(dataset.sessions)}")
    for item in dataset.cars[:sample] + dataset.stations[:sample] + dataset.sessions[:sample]:
        print("   ", item)


def check(name: str, original: Dataset, loaded: Dataset) -> None:
    status = "OK" if same_dataset(original, loaded) else "HIBA – eltérés az adatokban!"
    print(f"  {name:<6} írás + visszaolvasás: {status}")


def run_oracle(dataset: Dataset, user: str = None) -> None:
    # csak akkor importáljuk, ha tényleg kell (így oracledb nélkül is fut a program)
    from data.basic.handler import sql

    user = user or os.environ.get("ORACLE_USER") or input("  Oracle felhasználónév: ")
    password = os.environ.get("ORACLE_PASSWORD") or getpass.getpass("  Oracle jelszó: ")

    connection = sql.connect(user, password)
    try:
        sql.write_dataset(dataset, connection)
        check("Oracle", dataset, sql.read_dataset(connection))

        print("\n  Top 5 állomás a töltések száma szerint (JOIN a táblák között):")
        for station_id, city, operator, count, kwh, price in sql.station_statistics(connection)[:5]:
            print(f"    {station_id}  {city:<20} {operator:<20} "
                  f"{count:>3} töltés  {float(kwh):>8.2f} kWh  {int(price):>9} Ft")
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Elektromos autók töltése – adatkezelés")
    parser.add_argument("-n", "--size", type=int, default=20,
                        help="a generálandó lista mérete (autók száma), alapértelmezés: 20")
    parser.add_argument("-o", "--output", default="output",
                        help="a kimeneti mappa, alapértelmezés: output")
    parser.add_argument("--oracle", action="store_true",
                        help="az adatok Oracle adatbázisba írása és visszaolvasása is")
    parser.add_argument("--user", help="Oracle felhasználónév (különben bekéri)")
    args = parser.parse_args()

    print(f"1) Adatgenerálás (n = {args.size})")
    dataset = generate_dataset(args.size)
    print_summary(dataset)

    print(f"\n2) Fájlok írása és visszaolvasása ({args.output}/ mappa)")
    csv_path = os.path.join(args.output, "csv")
    json_path = os.path.join(args.output, "json")
    xlsx_path = os.path.join(args.output, "xlsx")

    csv_dict.write_dataset(dataset, csv_path)
    check("CSV", dataset, csv_dict.read_dataset(csv_path))

    my_json.write_dataset(dataset, json_path)
    check("JSON", dataset, my_json.read_dataset(json_path))

    xlsx.write_dataset(dataset, xlsx_path)
    check("XLSX", dataset, xlsx.read_dataset(xlsx_path))

    if args.oracle:
        print("\n3) Oracle adatbázis")
        run_oracle(dataset, args.user)
    else:
        print("\n(Az Oracle-részhez futtasd így: python main.py --oracle)")


if __name__ == "__main__":
    main()
