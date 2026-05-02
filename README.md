# AI-Based MCQ Grader using Computer Vision

A Python desktop application that grades MCQ answer sheets from photos/scans using classical computer vision.

## Features

- Template setup UI for number of questions, options, and answer key
- Single-image grading workflow with step-by-step preview
- Robust sheet detection and perspective rectification
- Bubble detection with adaptive scoring (supports blue/black ink)
- Visual result overlays (per-question correct/wrong indicators)
- Results dashboard with score cards, chart, and per-question table
- JSON-based template persistence with optional calibration anchors

## Tech Stack

- Python 3.x
- OpenCV (`opencv-python`)
- NumPy
- CustomTkinter
- Pillow
- Matplotlib

## Project Structure

```text
files/
├─ main.py               # Entry point
├─ app.py                # Main window and view routing
├─ setup_view.py         # Template setup screen
├─ grade_view.py         # Image upload and grading trigger
├─ results_view.py       # Results dashboard and chart
├─ pipeline.py           # End-to-end CV orchestration
├─ preprocessing.py      # Grayscale/blur/edges/threshold
├─ sheet_detector.py     # Sheet contour + perspective transform
├─ bubble_detector.py    # Bubble localization + fill detection
├─ grader.py             # Grading policy and result data
├─ template_manager.py   # Template load/save/validation
├─ template.json         # Saved template data
├─ requirements.txt
└─ README.md
```

## Setup

### 1) Clone or open the project

```bash
git clone <your-repo-url>
cd <repo-folder>
```

### 2) Create and activate virtual environment (recommended)

#### Windows (cmd)

```bat
python -m venv .venv
.venv\Scripts\activate
```

### 3) Install dependencies

```bash
pip install -r requirements.txt
```

### 4) Run the app

```bash
python main.py
```

## How to Use

1. Open **Setup Template**
    - Set number of questions
    - Select option labels (A/B/C/D...)
    - Select correct option(s) for each question
    - Click **Save Template**

2. Open **Grade Sheet**
    - Click **Browse Image...**
    - Select one sheet image
    - Click **Run Grading**

3. Open **Results**
    - See total score, chart summary, and per-question outcomes
    - Review annotated debug image steps

## CV Pipeline (Execution Order)

1. `load_image` → read source image
2. `preprocess_pipeline` → grayscale + blur + Canny + adaptive threshold
3. `detect_and_rectify` → detect sheet boundary and warp to top-down view
4. `analyse_bubbles` → infer selected options from bubble grid
5. `grade_sheet` → compare detected answers with key
6. `_draw_result_overlay` → draw per-question colored boxes and labels

## Output / Persistence

- Grading outputs are shown in UI (not stored as a DB record)
- Template and calibration are stored in:
  - `template.json`

## Accuracy Tips

- Keep all 4 page corners visible
- Use even lighting and avoid shadows
- Keep camera roughly top-down (small tilt is okay)
- Ensure bubbles are clearly filled
- Use a contrasting background under the sheet

## Known Limitations

- Very blurry or dark images can reduce detection quality
- Major custom sheet layouts may need recalibration/template adjustment

## Resume Summary (optional)

Built a desktop AI-based MCQ grader using OpenCV and Python, implementing sheet detection, perspective correction, bubble analysis, and automated scoring with explainable visual overlays and a complete CustomTkinter workflow.

## License

This project is for academic and learning purposes. Add a formal license if you plan to distribute it publicly.
