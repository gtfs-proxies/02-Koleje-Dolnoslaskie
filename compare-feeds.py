#!/usr/bin/env python3
"""Compare a built feed with the archive it came from, day by day.

    compare-feeds.py google_transit.zip published=02-Koleje-Dolnoslaskie.zip

Trips are compared by route number and type, stops and times, not by ID. Prints the days that
differ as a Markdown table. Fails if there are any.
"""

import argparse
from collections import Counter, defaultdict
import csv
import datetime as dt
from io import TextIOWrapper
import sys
import zipfile

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def rows(archive, name):
    if name in archive.namelist():
        with archive.open(name) as raw:
            yield from csv.DictReader(TextIOWrapper(raw, encoding="utf-8-sig", newline=""))


def parse_date(text):
    return dt.datetime.strptime(text.strip(), "%Y%m%d").date()


def seconds(text):
    hours, minutes, secs = text.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + int(secs)


def service_dates(archive):
    services = defaultdict(set)
    for row in rows(archive, "calendar.txt"):
        day, end = parse_date(row["start_date"]), parse_date(row["end_date"])
        while day <= end:
            if row[WEEKDAYS[day.weekday()]] == "1":
                services[row["service_id"]].add(day)
            day += dt.timedelta(days=1)
    for row in rows(archive, "calendar_dates.txt"):
        days = services[row["service_id"]]
        change = days.add if row["exception_type"] == "1" else days.discard
        change(parse_date(row["date"]))
    return services


def journeys(path, start):
    """For every date from the start on, how often each journey runs."""
    with zipfile.ZipFile(path) as archive:
        services = service_dates(archive)
        # gtfs-feed-builder changes the case of long names.
        routes = {
            row["route_id"]: (row["route_short_name"].strip()
                              or row["route_long_name"].strip().lower(), row["route_type"])
            for row in rows(archive, "routes.txt")
        }
        calls = defaultdict(list)
        for row in rows(archive, "stop_times.txt"):
            calls[row["trip_id"]].append((
                int(row["stop_sequence"]), row["stop_id"],
                seconds(row["arrival_time"]), seconds(row["departure_time"])))
        result = defaultdict(Counter)
        for row in rows(archive, "trips.txt"):
            stops = calls[row["trip_id"]]
            if len(stops) >= 2:
                journey = routes[row["route_id"]], tuple(call[1:] for call in sorted(stops))
                for day in services[row["service_id"]]:
                    if day >= start:
                        result[day][journey] += 1
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from", dest="start", type=dt.date.fromisoformat,
                        default=dt.datetime.now(dt.timezone.utc).date(),
                        help="first date to compare (default: the current UTC date)")
    parser.add_argument("archive", help="the archive of Koleje Dolnośląskie")
    parser.add_argument("feed", metavar="NAME=ZIP")
    args = parser.parse_args()
    name, _, path = args.feed.partition("=")

    expected, built = journeys(args.archive, args.start), journeys(path, args.start)
    days = sorted(expected.keys() | built.keys())
    if not days:
        parser.error(f"no trips from {args.start} on")
    different = []
    for day in days:
        # Wrong trips belong to another date, or run more often than in the archive.
        missing = (expected[day] - built[day]).total()
        wrong = (built[day] - expected[day]).total()
        if missing or wrong:
            different.append(f"| {day:%Y-%m-%d %a} | {expected[day].total()} | {missing} | {wrong} |")
    if different:
        print(f"| Date | Trips in the archive | {name}: missing | {name}: wrong |")
        print("| --- | ---: | ---: | ---: |")
        print("\n".join(different), end="\n\n")
    print(f"- **{name}**: {len(days) - len(different)} of {len(days)} days match the archive, "
          f"which has {sum(trips.total() for trips in expected.values())} trips on them")
    return 1 if different else 0


if __name__ == "__main__":
    sys.exit(main())
