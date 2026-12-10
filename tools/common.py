"""Shared helpers for the synthetic data generators.

Everything produced by these scripts is invented. No value is derived from,
sampled from, or modelled on real records.
"""
from __future__ import annotations

import csv
import random
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

# The date the data is generated "as of". The Power Query loader shifts every
# activity date by (today - ANCHOR) on refresh, so reports that use TODAY()
# keep showing recent activity no matter when they are opened.
ANCHOR = date(2026, 12, 10)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def make_rng(seed: int) -> random.Random:
    return random.Random(seed)


def guid(rng: random.Random, upper: bool = True) -> str:
    g = str(uuid.UUID(int=rng.getrandbits(128), version=4))
    return g.upper() if upper else g


def fmt(value):
    """Serialise one cell. None becomes an empty cell (loaded as null)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%dT%H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, float):
        return repr(round(value, 4))
    return str(value)


def write_csv(folder: str, name: str, columns: list[str], rows: list[dict]) -> Path:
    out_dir = DATA_DIR / folder
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.csv"
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            missing = set(columns) - set(row)
            if missing:
                raise KeyError(f"{name}: row is missing {sorted(missing)}")
            writer.writerow([fmt(row[c]) for c in columns])
    print(f"  {folder}/{name}.csv  rows={len(rows)}")
    return path


def at(day: date, hour: int = 0, minute: int = 0, second: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, second)


def rand_time(rng: random.Random, day: date, start_hour: int = 7, end_hour: int = 22) -> datetime:
    return at(day, rng.randint(start_hour, end_hour - 1), rng.randint(0, 59), rng.randint(0, 59))


def days_ago(n: int) -> date:
    return ANCHOR - timedelta(days=n)


def weighted(rng: random.Random, options: dict):
    keys = list(options)
    return rng.choices(keys, weights=[options[k] for k in keys], k=1)[0]


def clamp(value, low, high):
    return max(low, min(high, value))


FIRST_NAMES_F = [
    "Alba", "Bruna", "Carla", "Dalia", "Elisa", "Fabia", "Greta", "Helga", "Ines", "Jimena",
    "Katia", "Lidia", "Mirta", "Nadia", "Olaya", "Perla", "Rita", "Selma", "Tania", "Ursula",
    "Vera", "Wanda", "Ximena", "Yolanda", "Zaida", "Amparo", "Belen", "Celia", "Delia", "Edurne",
]
FIRST_NAMES_M = [
    "Abel", "Bruno", "Ciro", "Dario", "Elian", "Fabio", "Gael", "Hugo", "Ivo", "Joel",
    "Kilian", "Leon", "Mauro", "Nilo", "Omar", "Pol", "Quino", "Rafa", "Saul", "Teo",
    "Unai", "Vito", "Walter", "Xavi", "Yago", "Zeno", "Adan", "Blas", "Cesar", "Dimas",
]
LAST_NAMES = [
    "Alarcon", "Bermudez", "Carrasco", "Delgado", "Escobar", "Figueroa", "Gallardo", "Henriquez",
    "Ibarra", "Jara", "Lagos", "Maldonado", "Navarrete", "Olivares", "Palma", "Quezada", "Riquelme",
    "Saavedra", "Tapia", "Urrutia", "Valdes", "Yanez", "Zamora", "Aravena", "Bustos", "Cifuentes",
    "Donoso", "Espinoza", "Fuentealba", "Garrido", "Herrera", "Inostroza", "Leiva", "Miranda",
]


class RawDatabase:
    """Collects tables shaped like the source system and writes them as CSV.

    Besides one ``<Schema>.<Table>.csv`` per table it writes ``_schema.csv``,
    which lists every column with its type. The Power Query mock of
    ``Sql.Database`` reads that file to type the columns, so the report
    queries can navigate ``Source{[Schema=..., Item=...]}[Data]`` as usual.

    Column types: text, int, number, logical, date, datetime.
    A trailing ``*`` (for example ``datetime*``) marks an activity date that is
    shifted forward on refresh to keep the demo data recent.
    """

    def __init__(self, folder: str):
        self.folder = folder
        self.schema_rows: list[dict] = []
        out_dir = DATA_DIR / folder
        if out_dir.exists():
            for old in out_dir.glob("*.csv"):
                old.unlink()

    def table(self, schema: str, item: str, columns: dict[str, str], rows: list[dict]) -> None:
        names = list(columns)
        write_csv(self.folder, f"{schema}.{item}", names, [{c: r.get(c) for c in names} for r in rows])
        for name, kind in columns.items():
            self.schema_rows.append({"Schema": schema, "Item": item, "Column": name,
                                     "Type": kind.rstrip("*"), "Shift": 1 if kind.endswith("*") else 0})

    def write_schema(self) -> None:
        write_csv(self.folder, "_schema", ["Schema", "Item", "Column", "Type", "Shift"], self.schema_rows)
