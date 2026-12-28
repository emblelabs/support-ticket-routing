"""Compare two room calls and one phone in a fictional, offline clinic queue."""

import argparse
import csv
import sys
from typing import NamedTuple


class Update(NamedTuple):
    visit: str
    revision: int
    ticket: str
    destination: str


# A revision belongs to the whole visit, including the move between services.
DESK = Update("visit-A", 1, "A17", "D2")
TRANSFER = Update("visit-A", 2, "A17", "WAIT")
ROOM = Update("visit-A", 3, "A17", "R5")
PHARMACY = Update("visit-B", 1, "B17", "C4")

# Check the expected directions after every delivery, even if a later one fixes them.
# The room and phone get their own updates. None means no new message.
# OFFLINE means the disconnected phone has clearly marked its view as stale.
STEPS = [
    # name           room       phone      expected room A17, room B17, phone A17
    ("register",     DESK,      DESK,      ("D2",   "WAIT", "D2")),
    ("disconnect",   None,      "OFFLINE", ("D2",   "WAIT", "OFFLINE")),
    ("transfer",     TRANSFER,  None,      ("WAIT", "WAIT", "OFFLINE")),
    ("room_call",    ROOM,      None,      ("R5",   "WAIT", "OFFLINE")),
    ("pharmacy",     PHARMACY,  None,      ("R5",   "C4",   "OFFLINE")),
    ("reconnect",    None,      ROOM,      ("R5",   "C4",   "R5")),
    ("late_screen",  DESK,      None,      ("R5",   "C4",   "R5")),
    ("late_phone",   None,      DESK,      ("R5",   "C4",   "R5")),
    ("repeat_room",  ROOM,      ROOM,      ("R5",   "C4",   "R5")),
]
HEADER = ["step", "screen_A17", "screen_B17", "phone_A17"]
CODES = {"WAIT", "D2", "R5", "C4", "OFFLINE", "OTHER", "MULTIPLE"}
RULES = ("number", "visit", "visit_revision")


def simulate(rule):
    board, handset = {}, {}

    def deliver(state, update):
        if update is None:
            return
        key = update.ticket[1:] if rule == "number" else update.visit
        previous = state.get(key)
        if rule == "visit_revision" and previous and update.revision <= previous.revision:
            return
        state[key] = update

    def screen(ticket):
        return next((u.destination for u in board.values() if u.ticket == ticket), "WAIT")

    online = True
    for step, room, phone, _ in STEPS:
        deliver(board, room)
        if phone == "OFFLINE":
            online = False
        elif phone is not None:
            online = True
            deliver(handset, phone)
        direction = next(iter(handset.values())).destination if online else "OFFLINE"
        yield step, screen("A17"), screen("B17"), direction


def grade(path):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        if next(rows, None) != HEADER:
            raise ValueError
        faults = []
        for step, _, _, expected in STEPS:
            row = next(rows, [])
            if len(row) != 4 or row[0] != step or not CODES.issuperset(row[1:]):
                raise ValueError
            for label, seen, wanted in zip(HEADER[1:], row[1:], expected):
                if seen != wanted:
                    faults.append(f"{step} {label} expected {wanted}, saw {seen}")
        if next(rows, None) is not None:
            raise ValueError
    for fault in faults:
        print(fault)
    print(f"{len(faults)} mismatches across {len(STEPS) * 3} observations")
    return int(bool(faults))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", metavar="CSV", help="grade a completed supplier sheet")
    args = parser.parse_args()
    if args.check is not None:
        try:
            return grade(args.check)
        except (OSError, ValueError, csv.Error):
            print("Incomplete or invalid sheet. Check the nine steps and codes.", file=sys.stderr)
            return 2
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["rule", *HEADER, "match"])
    for rule in RULES:
        for row, (_, _, _, expected) in zip(simulate(rule), STEPS):
            writer.writerow([rule, *row, "yes" if row[1:] == expected else "no"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
