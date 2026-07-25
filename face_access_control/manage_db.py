"""
manage_db.py
------------
Small utility to inspect or edit the enrolled-faces database.

Usage:
    python manage_db.py list
    python manage_db.py remove --name "Alice"
"""

import argparse
import os
import pickle

BASE_DIR = os.path.dirname(__file__)
ENCODINGS_PATH = os.path.join(BASE_DIR, "data", "encodings.pickle")


def load_database():
    if not os.path.exists(ENCODINGS_PATH):
        print("[INFO] No database found yet. Enroll someone first with enroll_face.py.")
        return {"encodings": [], "names": []}
    with open(ENCODINGS_PATH, "rb") as f:
        return pickle.load(f)


def save_database(db):
    with open(ENCODINGS_PATH, "wb") as f:
        pickle.dump(db, f)


def list_people(db):
    if not db["names"]:
        print("[INFO] Database is empty.")
        return
    counts = {}
    for n in db["names"]:
        counts[n] = counts.get(n, 0) + 1
    print("Enrolled people:")
    for name, count in sorted(counts.items()):
        print(f"  - {name} ({count} sample(s))")


def remove_person(db, name):
    keep_encodings = []
    keep_names = []
    removed = 0
    for enc, n in zip(db["encodings"], db["names"]):
        if n == name:
            removed += 1
            continue
        keep_encodings.append(enc)
        keep_names.append(n)

    if removed == 0:
        print(f"[WARN] No entries found for '{name}'.")
        return db

    db["encodings"] = keep_encodings
    db["names"] = keep_names
    save_database(db)
    print(f"[INFO] Removed {removed} sample(s) for '{name}'.")
    return db


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manage the face-recognition database.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List enrolled people")

    remove_parser = sub.add_parser("remove", help="Remove a person from the database")
    remove_parser.add_argument("--name", required=True, help="Name of the person to remove")

    args = parser.parse_args()
    database = load_database()

    if args.command == "list":
        list_people(database)
    elif args.command == "remove":
        remove_person(database, args.name)
