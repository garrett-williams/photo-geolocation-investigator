# Testing and Validation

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

- Primary-task success: 8/9 (88.9%)
- GPS extraction success: 3/3 (100%)
- Useful OCR detection: 3/3 (100%)
- Correct location in candidate set: 2/3 (66.7%)
- Correct insufficient-evidence refusal: 3/3 (100%)
- Report interface availability: 9/9 (100%)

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
