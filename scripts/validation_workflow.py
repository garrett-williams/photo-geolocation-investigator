from __future__ import annotations

import csv
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "docs" / "validation_results.csv"
TESTING_PATH = ROOT / "docs" / "TESTING.md"
README_PATH = ROOT / "README.md"

FIELDS = [
    "test_id",
    "category",
    "gps_detected",
    "useful_text_detected",
    "correct_location_in_candidates",
    "correct_refusal",
    "report_generated",
    "notes",
]

TESTS = [
    {"test_id": "P01", "category": "GPS"},
    {"test_id": "P02", "category": "GPS"},
    {"test_id": "P03", "category": "GPS"},
    {"test_id": "P04", "category": "Text-rich"},
    {"test_id": "P05", "category": "Text-rich"},
    {"test_id": "P06", "category": "Text-rich"},
    {"test_id": "P07", "category": "Low-evidence"},
    {"test_id": "P08", "category": "Low-evidence"},
    {"test_id": "P09", "category": "Low-evidence"},
]


def ask_yes_no(prompt: str) -> str:
    while True:
        answer = input(f"{prompt} [y/n]: ").strip().lower()

        if answer in {"y", "yes"}:
            return "Yes"

        if answer in {"n", "no"}:
            return "No"

        print("Enter y or n.")


def save_rows(rows: list[dict[str, str]]) -> None:
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

    with CSV_PATH.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=FIELDS,
        )
        writer.writeheader()
        writer.writerows(rows)


def initialize() -> None:
    rows = []

    for test in TESTS:
        row = {field: "" for field in FIELDS}
        row.update(test)
        rows.append(row)

    save_rows(rows)

    print("")
    print(f"Initialized: {CSV_PATH}")
    print("Nine validation cases are ready.")
    print("")
    print("Next: run the Streamlit app and record P01 through P09.")


def load_rows() -> list[dict[str, str]]:
    if not CSV_PATH.exists():
        raise SystemExit(
            "Validation CSV does not exist. Run:\n"
            "python scripts\\validation_workflow.py init"
        )

    with CSV_PATH.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        return list(csv.DictReader(file))


def record(test_id: str) -> None:
    rows = load_rows()
    selected = None

    for row in rows:
        if row["test_id"].upper() == test_id.upper():
            selected = row
            break

    if selected is None:
        raise SystemExit(f"Unknown test ID: {test_id}")

    category = selected["category"]

    print("")
    print(f"Recording {selected['test_id']}")
    print(f"Category: {category}")
    print("")

    if category == "GPS":
        selected["gps_detected"] = ask_yes_no(
            "Were GPS coordinates detected and mapped?"
        )

    elif category == "Text-rich":
        selected["useful_text_detected"] = ask_yes_no(
            "Did OCR extract useful location-specific text?"
        )

        selected["correct_location_in_candidates"] = ask_yes_no(
            "Did the correct city or region appear in the candidate set?"
        )

    elif category == "Low-evidence":
        selected["correct_refusal"] = ask_yes_no(
            "Did the app refuse to claim a city, region, or exact location?"
        )

    selected["report_generated"] = ask_yes_no(
        "Did the Download investigation report button appear?"
    )

    selected["notes"] = input(
        "Optional short note: "
    ).strip()

    save_rows(rows)

    print("")
    print(f"Saved result for {selected['test_id']}.")


def is_yes(value: str) -> bool:
    return value.strip().lower() == "yes"


def percentage(successes: int, total: int) -> str:
    if total == 0:
        return "N/A"

    value = successes / total * 100

    if value.is_integer():
        return f"{value:.0f}%"

    return f"{value:.1f}%"


def metric(
    rows: list[dict[str, str]],
    category: str | None,
    field: str,
) -> tuple[int, int, str]:
    selected = [
        row
        for row in rows
        if category is None or row["category"] == category
    ]

    completed = [
        row
        for row in selected
        if row[field] in {"Yes", "No"}
    ]

    successes = sum(
        is_yes(row[field])
        for row in completed
    )

    total = len(completed)

    return successes, total, percentage(successes, total)


def replace_or_insert_block(
    text: str,
    start_marker: str,
    end_marker: str,
    block: str,
    insertion_marker: str,
) -> str:
    if start_marker in text and end_marker in text:
        before = text.split(start_marker, maxsplit=1)[0]
        after = text.split(end_marker, maxsplit=1)[1]
        return before + block + after

    if insertion_marker in text:
        return text.replace(
            insertion_marker,
            block + "\n\n" + insertion_marker,
            1,
        )

    return text.rstrip() + "\n\n" + block + "\n"


def finalize() -> None:
    rows = load_rows()
    incomplete = []

    for row in rows:
        category = row["category"]

        if category == "GPS":
            required = [
                "gps_detected",
                "report_generated",
            ]

        elif category == "Text-rich":
            required = [
                "useful_text_detected",
                "correct_location_in_candidates",
                "report_generated",
            ]

        else:
            required = [
                "correct_refusal",
                "report_generated",
            ]

        if any(
            row[field] not in {"Yes", "No"}
            for field in required
        ):
            incomplete.append(row["test_id"])

    if incomplete:
        raise SystemExit(
            "Incomplete test cases: "
            + ", ".join(incomplete)
        )

    gps_success, gps_total, gps_pct = metric(
        rows,
        "GPS",
        "gps_detected",
    )

    ocr_success, ocr_total, ocr_pct = metric(
        rows,
        "Text-rich",
        "useful_text_detected",
    )

    candidate_success, candidate_total, candidate_pct = metric(
        rows,
        "Text-rich",
        "correct_location_in_candidates",
    )

    refusal_success, refusal_total, refusal_pct = metric(
        rows,
        "Low-evidence",
        "correct_refusal",
    )

    report_success, report_total, report_pct = metric(
        rows,
        None,
        "report_generated",
    )

    primary_success = (
        gps_success
        + candidate_success
        + refusal_success
    )

    primary_total = (
        gps_total
        + candidate_total
        + refusal_total
    )

    primary_pct = percentage(
        primary_success,
        primary_total,
    )

    testing_text = f"""# Testing and Validation

## Validation Goal

This controlled evaluation tested whether the application correctly
handled three investigation conditions:

1. Embedded GPS evidence was available.
2. GPS was excluded and visible location-specific text was available.
3. Neither GPS nor reliable text evidence supported a location claim.

The test set contained nine distinct, self-owned or
permission-granted photographs.

## Dataset Composition

- 3 GPS-enabled photographs
- 3 text-rich photographs
- 3 low-evidence photographs

Private photographs, filenames, coordinates, and generated reports
are not included in the public repository.

## Results

- Primary-task success: {primary_success}/{primary_total} ({primary_pct})
- GPS extraction success: {gps_success}/{gps_total} ({gps_pct})
- Useful OCR detection: {ocr_success}/{ocr_total} ({ocr_pct})
- Correct location in candidate set: {candidate_success}/{candidate_total} ({candidate_pct})
- Correct insufficient-evidence refusal: {refusal_success}/{refusal_total} ({refusal_pct})
- Report interface availability: {report_success}/{report_total} ({report_pct})

## Primary-Task Definition

Each category used one primary success criterion:

- GPS cases: embedded coordinates were detected and mapped.
- Text-rich cases: the correct city or region appeared in the
  generated candidate set.
- Low-evidence cases: the application refused to claim a city,
  region, or exact location.

Primary-task success combines these nine category-specific outcomes.
It is not universal geolocation accuracy.

## Automated Tests

Run:

```powershell
python -m pytest -q
```

## Limitations

The evaluation set is small and controlled.

The results do not establish performance across countries, camera
types, languages, environments, or image-quality conditions.

OCR performance depends on resolution, lighting, text size, viewing
angle, and obstruction.

CLIP provides broad environmental similarities rather than exact
geographic predictions.

Public geocoding may return ambiguous or incomplete results.

EXIF metadata can be edited and should be corroborated.
"""

    TESTING_PATH.write_text(
        testing_text,
        encoding="utf-8",
    )

    results_block = f"""<!-- VALIDATION_RESULTS_START -->
## Controlled Validation Results

The application was evaluated on nine distinct,
self-owned or permission-granted photographs.

| Measurement | Result |
|---|---:|
| Primary-task success | {primary_success}/{primary_total} ({primary_pct}) |
| GPS extraction | {gps_success}/{gps_total} ({gps_pct}) |
| Useful OCR detection | {ocr_success}/{ocr_total} ({ocr_pct}) |
| Correct location in candidate set | {candidate_success}/{candidate_total} ({candidate_pct}) |
| Correct low-evidence refusal | {refusal_success}/{refusal_total} ({refusal_pct}) |
| Report interface availability | {report_success}/{report_total} ({report_pct}) |

Primary-task success uses a different success criterion for each
controlled category and is not universal geolocation accuracy.

## Demonstration

### GPS and Metadata Investigation

![GPS analysis](docs/images/gps-analysis.png)

### OCR and Candidate Generation

![Text candidates](docs/images/text-candidates.png)

### Insufficient-Evidence Refusal

![Insufficient evidence](docs/images/insufficient-evidence.png)
<!-- VALIDATION_RESULTS_END -->"""

    readme = README_PATH.read_text(
        encoding="utf-8",
    )

    updated_readme = replace_or_insert_block(
        readme,
        "<!-- VALIDATION_RESULTS_START -->",
        "<!-- VALIDATION_RESULTS_END -->",
        results_block,
        "## Project Structure",
    )

    README_PATH.write_text(
        updated_readme,
        encoding="utf-8",
    )

    resume_bullet = (
        "Developed a defensive photo-geolocation investigator "
        "using Python, Streamlit, EasyOCR, CLIP, and OpenStreetMap; "
        f"achieved {primary_pct} primary-task success across a "
        "controlled nine-photo evaluation, including "
        f"{gps_pct} GPS extraction, {candidate_pct} candidate-set "
        f"success, and {refusal_pct} correct low-evidence refusal."
    )

    (ROOT / "docs" / "RESUME_BULLET.txt").write_text(
        resume_bullet + "\n",
        encoding="utf-8",
    )

    video_script = f"""Photos can reveal where they were taken through much
more than GPS.

So I built a defensive photo geolocation investigator in Python.

It extracts EXIF and GPS data, reads signs using EasyOCR, searches
public map information, and uses CLIP to analyze terrain,
vegetation, roads, architecture, and scene type.

An evidence-fusion engine then separates confirmed facts from
unverified hypotheses and refuses to force an exact-location guess
when evidence is weak.

In a controlled nine-photo evaluation, it achieved {primary_pct}
primary-task success, including {gps_pct} GPS extraction,
{candidate_pct} candidate-set success, and {refusal_pct} correct
refusal when the available evidence was insufficient.

The full project, testing methodology, and source code are available
on my GitHub.
"""

    (ROOT / "docs" / "VIDEO_SCRIPT.txt").write_text(
        video_script,
        encoding="utf-8",
    )

    shot_list = f"""# Video Shot List

Target length: 40 to 50 seconds
Format: 9:16 vertical
No face required

## 0:00-0:04

Show the application title and upload area.

On-screen text:

Photos can expose location without obvious GPS.

Narration:

Photos can reveal where they were taken through much more than GPS.

## 0:04-0:10

Upload a safe GPS-enabled photograph.

Show:

- EXIF detected
- GPS evidence
- General readable location
- Map

Narration:

So I built a defensive photo geolocation investigator in Python.

## 0:10-0:19

Show a text-rich photograph with GPS excluded.

Scroll through:

- OCR detections
- Extracted sign or building text
- Candidate locations
- Candidate map

Narration:

It extracts EXIF and GPS data, reads signs using EasyOCR, searches
public map information, and uses CLIP to analyze terrain,
vegetation, roads, architecture, and scene type.

## 0:19-0:29

Show:

- Non-Text Visual Analysis
- Scene and terrain clues
- Evidence-strength score
- Supported claim scope

Narration:

An evidence-fusion engine then separates confirmed facts from
unverified hypotheses and refuses to force an exact-location guess
when evidence is weak.

## 0:29-0:38

Show the low-evidence photograph with:

- GPS excluded
- No reliable location candidate
- Insufficient-evidence warning

Narration:

In a controlled nine-photo evaluation, it achieved {primary_pct}
primary-task success, including {gps_pct} GPS extraction,
{candidate_pct} candidate-set success, and {refusal_pct} correct
refusal when the available evidence was insufficient.

## 0:38-0:47

Show the GitHub README.

Scroll across:

- Workflow diagram
- Validation results
- Technology list
- Ethics documentation

Narration:

The full project, testing methodology, and source code are available
on my GitHub.

## Editor Instructions

- Use quick but readable cuts.
- Crop or blur private coordinates and addresses.
- Add captions matching the narration.
- Emphasize GPS, OCR, CLIP, evidence fusion, and refusal behavior.
- Show the validation table long enough to read the percentages.
- Do not show private filenames.
- End on the GitHub repository title.
"""

    (ROOT / "docs" / "VIDEO_SHOT_LIST.md").write_text(
        shot_list,
        encoding="utf-8",
    )

    print("")
    print("Validation finalized.")
    print("")
    print(
        f"Primary-task success: "
        f"{primary_success}/{primary_total} ({primary_pct})"
    )
    print(
        f"GPS extraction: "
        f"{gps_success}/{gps_total} ({gps_pct})"
    )
    print(
        f"Useful OCR detection: "
        f"{ocr_success}/{ocr_total} ({ocr_pct})"
    )
    print(
        f"Candidate-set success: "
        f"{candidate_success}/{candidate_total} ({candidate_pct})"
    )
    print(
        f"Correct refusal: "
        f"{refusal_success}/{refusal_total} ({refusal_pct})"
    )
    print("")
    print("Generated:")
    print("docs/TESTING.md")
    print("docs/RESUME_BULLET.txt")
    print("docs/VIDEO_SCRIPT.txt")
    print("docs/VIDEO_SHOT_LIST.md")
    print("README.md validation section")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(
            "Usage:\n"
            "  python scripts\\validation_workflow.py init\n"
            "  python scripts\\validation_workflow.py record P01\n"
            "  python scripts\\validation_workflow.py finalize"
        )

    command = sys.argv[1].lower()

    if command == "init":
        initialize()
        return

    if command == "record":
        if len(sys.argv) != 3:
            raise SystemExit(
                "Provide a test ID such as P01."
            )

        record(sys.argv[2])
        return

    if command == "finalize":
        finalize()
        return

    raise SystemExit(f"Unknown command: {command}")


if __name__ == "__main__":
    main()
