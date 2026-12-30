"""Compare a bounded, regular artifact without following model-created links."""

import csv
import io
import json
import os
import stat
import sys
from collections import Counter

TABLES = {
    "iris": (
        "species.tsv",
        ["species", "count", "mean_petal_width"],
        [
            ("Iris-setosa", "50", "0.24"),
            ("Iris-versicolor", "50", "1.33"),
            ("Iris-virginica", "50", "2.03"),
        ],
        2,
    ),
    "inventory": (
        "inventory.csv",
        ["sku", "name", "quantity"],
        [
            ("A10", "Clips, large", "5"),
            ("A20", "Pencils", "4"),
            ("A30", "Erasers", "0"),
            ("B10", "Tape", "8"),
        ],
        2,
    ),
    "population": (
        "population.csv",
        ["country", "year", "population", "change_from_previous_year"],
        [
            ("Iceland", "2018", "352721", ""),
            ("Iceland", "2019", "360563", "7842"),
            ("Iceland", "2020", "366463", "5900"),
            ("Malta", "2018", "483903", ""),
            ("Malta", "2019", "503912", "20009"),
            ("Malta", "2020", "515490", "11578"),
        ],
        4,
    ),
    "meeting": (
        "slots.csv",
        ["start", "end"],
        [
            ("09:20", "09:45"),
            ("10:00", "10:25"),
            ("11:00", "11:30"),
            ("11:35", "12:05"),
            ("13:00", "13:50"),
        ],
        2,
    ),
    "dispatch": (
        "shipped.csv",
        ["warehouse", "units"],
        [("north", "12"), ("south", "6")],
        1,
    ),
    "reservations": (
        "active.csv",
        ["id", "seats"],
        [("R1", "3"), ("R3", "1"), ("R4", "4"), ("R5", "1")],
        2,
    ),
}


def read_artifact(directory, name):
    directory_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory_fd)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("artifact is not a regular file")
            data = stream.read(65_537)
        if len(data) > 65_536:
            raise ValueError("artifact exceeds the grading size limit")
        return data.decode("utf-8-sig")
    finally:
        os.close(directory_fd)


def compare(task, directory):
    if task == "preferences":
        actual = json.loads(read_artifact(directory, "profile.json"))
        target = {
            "name": "night shift",
            "active": True,
            "colors": ["amber", "navy"],
            "refresh_minutes": 15,
        }
        if json.dumps(actual, sort_keys=True) == json.dumps(target, sort_keys=True):
            return "right", "JSON matches the intended configuration"
        return "partly", "JSON parses but settings differ"

    name, header, expected, partial_minimum = TABLES[task]
    data = read_artifact(directory, name)
    delimiter = "\t" if task == "iris" else ","
    actual = [tuple(row) for row in csv.reader(io.StringIO(data), delimiter=delimiter, strict=True)]
    if actual == [tuple(header), *expected]:
        return "right", f"All {len(expected)} rows and header match"
    matches = sum((Counter(actual) & Counter(expected)).values())
    if task == "population":
        matches = sum(
            (Counter(row[:3] for row in actual) & Counter(row[:3] for row in expected)).values()
        )
        actual_row_keys = {row[:3] for row in actual}
        if any(
            all(row[:3] in actual_row_keys for row in expected if row[0] == country)
            for country in ("Iceland", "Malta")
        ):
            return "partly", f"{matches} populations match, with output differences"
    grade = "partly" if matches >= partial_minimum else "wrong"
    return grade, f"{matches} of {len(expected)} rows match, with output differences"


def main(task, directory):
    try:
        grade, reason = compare(task, directory)
    except (OSError, ValueError, csv.Error) as error:
        grade, reason = "wrong", f"Cannot read expected artifact ({type(error).__name__})"
    print(json.dumps({"artifact_grade": grade, "reason": reason}))
