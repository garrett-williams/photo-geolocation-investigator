# Photo Geolocation Investigator

A defensive OSINT application that investigates where an authorized photograph may have been taken using embedded metadata, visible text, public geospatial information, and non-text visual clues.

The system combines EXIF and GPS extraction, OCR, reverse geocoding, candidate-location search, CLIP visual analysis, evidence fusion, conservative confidence scoring, interactive maps, and downloadable investigation reports.

> Use only photographs you own or have explicit permission to analyze.

## Core Capabilities

- Extracts safe EXIF metadata
- Detects embedded GPS coordinates
- Supports GPS holdout testing
- Reverse geocodes coordinates using OpenStreetMap data
- Extracts visible text using EasyOCR
- Filters low-confidence and meaningless OCR detections
- Generates candidate locations from visible text
- Maps embedded coordinates and candidate locations
- Uses CLIP to analyze scene type, terrain, vegetation, roads, and architecture
- Combines evidence into an explainable strength score
- Separates confirmed evidence from investigative hypotheses
- Refuses unsupported city or exact-location claims
- Exports a Markdown investigation report
- Accepts JPG, JPEG, PNG, WebP, HEIC, and HEIF images

## Investigation Workflow

```mermaid
flowchart TD
    A[Upload Authorized Photograph] --> B[Extract EXIF and GPS]
    A --> C[Run OCR]
    A --> D[Run CLIP Visual Analysis]
    B --> E[Reverse Geocode GPS]
    C --> F[Generate Text-Based Candidates]
    D --> G[Generate Environmental Clues]
    E --> H[Evidence Fusion]
    F --> H
    G --> H
    H --> I[Confidence and Claim Scope]
    I --> J[Map and Explainable Assessment]
    J --> K[Download Investigation Report]
```

## Evidence Model

### GPS Evidence

Embedded GPS provides a precise coordinate candidate and receives the highest evidence weight. GPS is not treated as absolute proof because EXIF metadata can be edited.

### OCR Evidence

OCR extracts visible text such as street signs, building names, business names, and trail markers. Text generates investigative candidates rather than verified locations.

### Visual Evidence

CLIP compares the photograph with predefined descriptions covering scene type, terrain, vegetation, road environment, and architecture.

Visual similarity is supporting evidence. It does not directly measure geolocation accuracy.

### Conservative Scoring

- GPS can support a coordinate-level candidate.
- Text can support an unconfirmed candidate-location hypothesis.
- Visual evidence alone cannot support a city or region claim.
- Insufficient evidence produces an explicit refusal.

The score measures evidence strength inside the application. It is not a calibrated probability that a proposed location is correct.

## Installation

Python 3.12 is recommended.

```powershell
git clone https://github.com/garrettw1006-ai/photo-geolocation-investigator.git
cd photo-geolocation-investigator
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run app.py
```

The first OCR and CLIP runs may take longer because pretrained model files must be downloaded and loaded.

## Testing

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Testing methodology is documented in `docs/TESTING.md`.

<!-- VALIDATION_RESULTS_START -->
## Controlled Validation Results

The application was evaluated on nine distinct,
self-owned or permission-granted photographs.

| Measurement | Result |
|---|---:|
| Primary-task success | 8/9 (88.9%) |
| GPS extraction | 3/3 (100%) |
| Useful OCR detection | 3/3 (100%) |
| Correct location in candidate set | 2/3 (66.7%) |
| Correct low-evidence refusal | 3/3 (100%) |
| Report interface availability | 9/9 (100%) |

Primary-task success uses a different success criterion for each
controlled category and is not universal geolocation accuracy.

## Demonstration

### GPS and Metadata Investigation

![GPS analysis](docs/images/gps-analysis.png)

### OCR and Candidate Generation

![Text candidates](docs/images/text-candidates.png)

### Insufficient-Evidence Refusal

![Insufficient evidence](docs/images/insufficient-evidence.png)
<!-- VALIDATION_RESULTS_END -->

## Project Structure

```text
photo-geolocation-investigator/
|-- app.py
|-- requirements.txt
|-- requirements-dev.txt
|-- README.md
|-- LICENSE
|-- .gitignore
|-- docs/
|   |-- ETHICS.md
|   |-- TESTING.md
|   |-- validation_results.csv
|   `-- images/
|-- outputs/
|   `-- .gitkeep
|-- private_test_images/
|-- sample_images/
|   `-- README.md
|-- src/
|   |-- evidence_utils.py
|   |-- exif_utils.py
|   |-- geocoding.py
|   |-- ocr_utils.py
|   `-- visual_utils.py
`-- tests/
    `-- test_evidence_utils.py
```

Private test photographs and generated reports are excluded from Git.

## Screenshots

Add safe demonstration screenshots using these filenames:

- `docs/images/gps-analysis.png`
- `docs/images/insufficient-evidence.png`

Do not expose private residences, personal documents, license plates, or unnecessarily precise private coordinates.

## Privacy and Ethical Use

This project is intended for personal privacy testing, authorized OSINT education, defensive cybersecurity demonstrations, and controlled research using owned or permission-granted photographs.

It is not intended for stalking, unauthorized surveillance, doxxing, or identifying another person's private location.

See `docs/ETHICS.md`.

## Limitations

- OCR may fail on small, blurred, angled, or obstructed text.
- Repeated business and road names can produce ambiguous candidates.
- Visual similarity does not prove geographic location.
- Public geocoding results may be incomplete or incorrect.
- EXIF data can be edited or removed.
- Results require human review and independent corroboration.

## Technologies

Python, Streamlit, Pillow, pillow-heif, EasyOCR, PyTorch, Hugging Face Transformers, OpenAI CLIP, Geopy, OpenStreetMap, Folium, and Pytest.

## License

Released under the MIT License.

## Disclaimer

This software is provided for educational and defensive purposes. Users are responsible for complying with applicable laws, privacy obligations, platform policies, and authorization requirements.
