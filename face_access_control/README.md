# Face Recognition Access Control (Python + Webcam)

A simple but complete access-control system: enroll authorized people via webcam,
then run live recognition that grants/denies access and logs every attempt.

## How it works

- **`enroll_face.py`** — captures a few photos of a person's face from the webcam,
  computes a 128-dimension face "encoding" for each, and stores them in
  `data/encodings.pickle`.
- **`access_control.py`** — opens the webcam, detects faces in real time, and
  compares each detected face against the stored encodings. Matches within the
  tolerance threshold are shown in green ("ACCESS GRANTED"); everyone else is
  shown in red ("ACCESS DENIED"). Every decision is logged to
  `logs/access_log.csv` with a timestamp.
- **`manage_db.py`** — list or remove enrolled people.

## Setup

1. **Python 3.9–3.11 recommended** (dlib, the face-detection backend, can be
   finicky on newer versions).

2. Install system build tools for `dlib` (only needed once):
   - **Windows:** install "Desktop development with C++" via Visual Studio
     Build Tools, and install [CMake](https://cmake.org/download/).
   - **macOS:** `brew install cmake`
   - **Linux (Debian/Ubuntu):** `sudo apt-get install build-essential cmake`

3. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

   If `pip install face_recognition` fails on `dlib`, try:
   ```bash
   pip install cmake
   pip install dlib
   pip install face_recognition
   ```

## Usage

### 1. Enroll people who should have access

```bash
python enroll_face.py --name "Alice" --samples 5
```

- A window opens showing your webcam feed with a green box around any detected face.
- Press **`c`** to capture a sample when the box is on your face (do this ~5 times,
  turning your head slightly each time for better accuracy).
- Press **`q`** to stop early.
- Repeat for each authorized person, e.g. `--name "Bob"`.

### 2. Run access control

```bash
python access_control.py
```

- Green box + name = recognized, authorized → **ACCESS GRANTED**
- Red box + "UNKNOWN" = not in the database → **ACCESS DENIED**
- Every decision is appended to `logs/access_log.csv`.
- Press **`q`** to stop.

Useful flags:
```bash
python access_control.py --tolerance 0.45   # stricter matching (fewer false accepts)
python access_control.py --tolerance 0.6    # looser matching (fewer false rejects)
python access_control.py --cooldown 10      # re-log the same person only every 10s
```

### 3. Manage enrolled people

```bash
python manage_db.py list
python manage_db.py remove --name "Alice"
```

## Tuning accuracy for security use

- **`--tolerance`** is the most important knob. Lower = stricter.
  - `0.6` is the library default (more permissive, higher false-accept risk).
  - `0.45–0.5` is a safer starting point for access control.
  - Test with your own enrolled faces and a few strangers before relying on it.
- Enroll **5–10 samples per person** in varied lighting/angles for better accuracy.
- This uses HOG-based detection (`model="hog"`), which is fast on CPU. For higher
  accuracy at the cost of speed (and ideally a GPU), you can switch to
  `model="cnn"` in both scripts.

## Important limitations — read before using for real security

This is a solid learning/prototype-grade system, but a few things to know before
treating it as a real access-control mechanism:

1. **Spoofing risk:** plain face recognition like this can potentially be fooled by
   a printed photo or a video/screen playback of an authorized person (no
   "liveness" detection is included). For real security deployments, pair this
   with liveness detection (blink/motion challenges, IR/depth cameras) or use it
   only as one factor alongside a badge/PIN.
2. **Not connected to a physical lock:** this demo only prints/logs
   "GRANTED"/"DENIED" and shows it on screen. Wiring it to an actual door
   (relay, smart lock API, GPIO on a Raspberry Pi, etc.) is a separate
   integration step.
3. **Lighting & camera quality** significantly affect accuracy — test in the
   actual deployment environment.
4. **Privacy & legal considerations:** biometric data (face encodings) is
   sensitive. Depending on your jurisdiction, storing and using it may require
   consent, disclosure, or compliance with biometric privacy laws (e.g. Illinois
   BIPA, GDPR in the EU/UK, India's DPDP Act). Make sure enrolled individuals
   know their face is being stored and used this way, and secure the
   `data/` folder (it contains face photos and encodings).

## Project structure

```
face_access_control/
├── enroll_face.py       # register new authorized faces
├── access_control.py    # live recognition + grant/deny + logging
├── manage_db.py          # list/remove enrolled people
├── requirements.txt
├── data/
│   ├── encodings.pickle  # created after first enrollment
│   └── known_faces/      # saved reference photos per person
└── logs/
    └── access_log.csv    # created after first run of access_control.py
```
