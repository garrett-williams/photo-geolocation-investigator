from src.evidence_utils import (
    build_assessment,
    build_markdown_report,
)


def test_gps_evidence_produces_very_high_strength():
    assessment = build_assessment(
        gps_available=True,
        gps_being_used=True,
        ignore_metadata=False,
        ocr_detections=[],
        text_candidates=[],
        visual_findings=[],
    )

    assert assessment["score"] >= 90
    assert assessment["label"] == "Very high"
    assert assessment["claim_scope"] == "Coordinate-level candidate"


def test_visual_evidence_alone_cannot_support_city_claim():
    assessment = build_assessment(
        gps_available=False,
        gps_being_used=False,
        ignore_metadata=False,
        ocr_detections=[],
        text_candidates=[],
        visual_findings=[
            {
                "category": "Terrain",
                "label": "rocky mountain terrain",
                "score": 0.72,
            },
            {
                "category": "Vegetation",
                "label": "pine forest vegetation",
                "score": 0.63,
            },
        ],
    )

    assert assessment["score"] <= 25
    assert assessment["label"] in {"Insufficient", "Low"}
    assert assessment["claim_scope"] == "No city or region claim supported"


def test_text_candidate_remains_conservative():
    assessment = build_assessment(
        gps_available=False,
        gps_being_used=False,
        ignore_metadata=False,
        ocr_detections=[{"text": "Prescott", "confidence": 0.91}],
        text_candidates=[
            {
                "display_name": "Prescott, Yavapai County, Arizona, USA",
                "matched_query": "Prescott",
                "latitude": 34.54,
                "longitude": -112.47,
                "country": "United States",
                "state": "Arizona",
                "city": "Prescott",
            }
        ],
        visual_findings=[],
    )

    assert assessment["score"] <= 55
    assert assessment["claim_scope"] == "Candidate-location hypothesis"
    assert "unconfirmed" in assessment["conclusion"].lower()


def test_report_contains_required_sections():
    assessment = build_assessment(
        gps_available=False,
        gps_being_used=False,
        ignore_metadata=False,
        ocr_detections=[],
        text_candidates=[],
        visual_findings=[],
    )

    report = build_markdown_report(
        file_name="test-image.jpg",
        assessment=assessment,
        gps_available=False,
        gps_being_used=False,
        latitude=None,
        longitude=None,
        ocr_detections=[],
        text_candidates=[],
        visual_findings=[],
    )

    assert "# Photo Geolocation Investigation Report" in report
    assert "## Assessment" in report
    assert "## GPS Evidence" in report
    assert "## OCR Evidence" in report
    assert "## Limitations" in report
    assert "## Ethical Use" in report
