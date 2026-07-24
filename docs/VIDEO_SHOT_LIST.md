# Video Shot List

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

In a controlled nine-photo evaluation, it achieved 88.9%
primary-task success, including 100% GPS extraction,
66.7% candidate-set success, and 100% correct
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
