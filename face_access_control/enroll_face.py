"""
enroll_face.py
---------------
Registers a new authorized person into the access-control system.

It captures several frames from the webcam, detects a face, computes
its 128-d encoding using the `face_recognition` library, and appends
it to a pickle database (data/encodings.pickle).

Usage:
    python enroll_face.py --name "Alice"

Options:
    --name       Person's name / ID (required)
    --samples    Number of good face samples to capture (default 5)
    --camera     Camera index (default 0)
"""

import argparse
import os
import pickle
import time

import cv2
import face_recognition

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
ENCODINGS_PATH = os.path.join(DATA_DIR, "encodings.pickle")
FACES_DIR = os.path.join(DATA_DIR, "known_faces")


def load_database():
    if os.path.exists(ENCODINGS_PATH):
        with open(ENCODINGS_PATH, "rb") as f:
            return pickle.load(f)
    return {"encodings": [], "names": []}


def save_database(db):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(ENCODINGS_PATH, "wb") as f:
        pickle.dump(db, f)


def enroll(name: str, samples: int, camera_index: int):
    os.makedirs(FACES_DIR, exist_ok=True)
    person_dir = os.path.join(FACES_DIR, name)
    os.makedirs(person_dir, exist_ok=True)

    db = load_database()

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {camera_index}")

    print(f"[INFO] Enrolling '{name}'. Look at the camera.")
    print("[INFO] Press 'c' to capture a sample when a face box is shown, 'q' to quit early.")

    captured = 0
    while captured < samples:
        ok, frame = cap.read()
        if not ok:
            print("[WARN] Failed to read frame from camera.")
            continue

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        boxes = face_recognition.face_locations(rgb, model="hog")

        display = frame.copy()
        for (top, right, bottom, left) in boxes:
            cv2.rectangle(display, (left, top), (right, bottom), (0, 255, 0), 2)

        cv2.putText(
            display,
            f"Captured {captured}/{samples} - press 'c' to capture, 'q' to quit",
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2,
        )
        cv2.imshow("Enroll Face", display)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord("c"):
            if len(boxes) != 1:
                print(f"[WARN] Expected exactly 1 face, found {len(boxes)}. Try again.")
                continue

            encodings = face_recognition.face_encodings(rgb, boxes)
            if not encodings:
                print("[WARN] Could not compute encoding, try again.")
                continue

            db["encodings"].append(encodings[0])
            db["names"].append(name)

            img_path = os.path.join(person_dir, f"{name}_{int(time.time())}.jpg")
            cv2.imwrite(img_path, frame)

            captured += 1
            print(f"[INFO] Captured sample {captured}/{samples} -> {img_path}")

    cap.release()
    cv2.destroyAllWindows()

    if captured > 0:
        save_database(db)
        print(f"[INFO] Saved {captured} new encodings for '{name}' to {ENCODINGS_PATH}")
        print(f"[INFO] Total identities in database: {len(set(db['names']))}")
    else:
        print("[INFO] No samples captured, nothing was saved.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Enroll a new face into the access-control database.")
    parser.add_argument("--name", required=True, help="Name or ID of the person to enroll")
    parser.add_argument("--samples", type=int, default=5, help="Number of samples to capture")
    parser.add_argument("--camera", type=int, default=0, help="Camera index")
    args = parser.parse_args()

    enroll(args.name, args.samples, args.camera)
