"""
access_control.py
------------------
Runs live face recognition against the enrolled database and grants
or denies access in real time.

Usage:
    python access_control.py
    python access_control.py --camera 0 --tolerance 0.5 --cooldown 5

Behavior:
    - Draws a green box + name for recognized/authorized faces -> "ACCESS GRANTED"
    - Draws a red box + "UNKNOWN" for unrecognized faces -> "ACCESS DENIED"
    - Logs every decision (timestamp, name, result) to logs/access_log.csv
    - A per-person cooldown avoids spamming the log for the same person
      standing in frame for a while.

Press 'q' to quit.
"""

import argparse
import csv
import os
import pickle
import time
from datetime import datetime

import cv2
import face_recognition

BASE_DIR = os.path.dirname(__file__)
ENCODINGS_PATH = os.path.join(BASE_DIR, "data", "encodings.pickle")
LOG_PATH = os.path.join(BASE_DIR, "logs", "access_log.csv")


def load_database():
    if not os.path.exists(ENCODINGS_PATH):
        raise FileNotFoundError(
            f"No encodings database found at {ENCODINGS_PATH}. "
            "Run enroll_face.py first to register at least one person."
        )
    with open(ENCODINGS_PATH, "rb") as f:
        return pickle.load(f)


def ensure_log():
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    if not os.path.exists(LOG_PATH):
        with open(LOG_PATH, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "name", "result", "confidence"])


def log_event(name: str, result: str, confidence: float):
    with open(LOG_PATH, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([datetime.now().isoformat(timespec="seconds"), name, result, f"{confidence:.3f}"])


def run(camera_index: int, tolerance: float, cooldown: int, resize_scale: float):
    db = load_database()
    known_encodings = db["encodings"]
    known_names = db["names"]

    if not known_encodings:
        raise RuntimeError("Database is empty. Enroll at least one face before running access control.")

    ensure_log()

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {camera_index}")

    last_logged = {}  # name -> last logged timestamp, for cooldown

    print("[INFO] Access control running. Press 'q' to quit.")

    while True:
        ok, frame = cap.read()
        if not ok:
            print("[WARN] Failed to read frame from camera.")
            continue

        small = cv2.resize(frame, (0, 0), fx=resize_scale, fy=resize_scale)
        rgb_small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

        boxes = face_recognition.face_locations(rgb_small, model="hog")
        encodings = face_recognition.face_encodings(rgb_small, boxes)

        for (top, right, bottom, left), face_encoding in zip(boxes, encodings):
            # Scale coordinates back up to the original frame size
            top = int(top / resize_scale)
            right = int(right / resize_scale)
            bottom = int(bottom / resize_scale)
            left = int(left / resize_scale)

            distances = face_recognition.face_distance(known_encodings, face_encoding)
            best_index = distances.argmin() if len(distances) else None

            name = "UNKNOWN"
            result = "DENIED"
            confidence = 0.0
            color = (0, 0, 255)  # red

            if best_index is not None and distances[best_index] <= tolerance:
                name = known_names[best_index]
                result = "GRANTED"
                confidence = 1 - distances[best_index]
                color = (0, 200, 0)  # green

            # Draw box + label
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            label = f"{name} ({result})"
            cv2.putText(frame, label, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            # Log with cooldown so the same person isn't logged every single frame
            now = time.time()
            key = name
            if key not in last_logged or (now - last_logged[key]) > cooldown:
                log_event(name, result, confidence)
                last_logged[key] = now
                print(f"[{datetime.now().strftime('%H:%M:%S')}] {name} -> {result} (confidence={confidence:.2f})")

        cv2.imshow("Access Control", frame)
        if (cv2.waitKey(1) & 0xFF) == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Live face-recognition access control.")
    parser.add_argument("--camera", type=int, default=0, help="Camera index")
    parser.add_argument(
        "--tolerance",
        type=float,
        default=0.5,
        help="Lower = stricter match. 0.6 is face_recognition's default; 0.45-0.5 is stricter for access control.",
    )
    parser.add_argument("--cooldown", type=int, default=5, help="Seconds before re-logging the same person")
    parser.add_argument(
        "--resize-scale",
        type=float,
        default=0.5,
        help="Downscale factor for detection speed (0.5 = half resolution, faster but less accurate on small/far faces)",
    )
    args = parser.parse_args()

    run(args.camera, args.tolerance, args.cooldown, args.resize_scale)
