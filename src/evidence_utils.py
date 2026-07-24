from __future__ import annotations

from typing import Any


def _confidence_label(score: int) -> str:
    if score >= 85:
        return "Very high"

    if score >= 65:
        return "High"

    if score >= 40:
        return "Moderate"

    if score >= 20:
        return "Low"

    return "Insufficient"


def build_assessment(
    *,
    gps_available: bool,
    gps_being_used: bool,
    ignore_metadata: bool,
    ocr_detections: list[dict[str, Any]],
    text_candidates: list[dict[str, Any]],
    visual_findings: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Combine the available evidence into a conservative assessment.

    The score measures evidence strength inside this application.
    It is not a calibrated probability that a location is correct.
    """
    score = 0
    reasons: list[str] = []
    limitations: list[str] = []

    if gps_being_used:
        score = 90

        reasons.append(
            "Embedded GPS coordinates are present and included "
            "in the investigation."
        )

        claim_scope = "Coordinate-level candidate"

        conclusion = (
            "Embedded GPS provides a precise coordinate candidate. "
            "The metadata should still be corroborated because EXIF "
            "fields can be edited."
        )

    else:
        claim_scope = "No city or region claim supported"

        conclusion = (
            "The available evidence does not support a reliable city, "
            "region, or exact-location claim."
        )

        if gps_available and ignore_metadata:
            limitations.append(
                "GPS metadata exists but was intentionally excluded."
            )

        else:
            limitations.append(
                "No usable embedded GPS evidence was included."
            )

    if ocr_detections:
        confidences = [
            float(item.get("confidence", 0.0))
            for item in ocr_detections
        ]

        average_confidence = (
            sum(confidences) / len(confidences)
        )

        strong_text_count = sum(
            confidence >= 0.60
            for confidence in confidences
        )

        text_points = min(
            15,
            3
            + (strong_text_count * 4)
            + round(average_confidence * 6),
        )

        score += text_points

        reasons.append(
            f"OCR produced {len(ocr_detections)} readable text "
            f"clue(s) with an average confidence of "
            f"{average_confidence:.0%}."
        )

    else:
        limitations.append(
            "No readable text survived the OCR quality filters."
        )

    if text_candidates:
        candidate_points = min(
            30,
            12 + (len(text_candidates) * 4),
        )

        score += candidate_points

        reasons.append(
            f"Visible text produced {len(text_candidates)} "
            "searchable location candidate(s)."
        )

        if not gps_being_used:
            first_candidate = text_candidates[0]

            conclusion = (
                "The strongest current hypothesis is "
                f"{first_candidate['display_name']}. "
                "This is an unconfirmed text-derived candidate, "
                "not a verified location."
            )

            claim_scope = "Candidate-location hypothesis"

    else:
        limitations.append(
            "Visible text did not produce a location candidate."
        )

    if visual_findings:
        categories = {
            str(item.get("category", "Unknown"))
            for item in visual_findings
        }

        strongest_visual_score = max(
            float(item.get("score", 0.0))
            for item in visual_findings
        )

        visual_points = min(
            12,
            (len(categories) * 2)
            + round(strongest_visual_score * 4),
        )

        score += visual_points

        reasons.append(
            f"CLIP produced supporting clues across "
            f"{len(categories)} visual category or categories; "
            f"the strongest similarity score was "
            f"{strongest_visual_score:.0%}."
        )

    else:
        limitations.append(
            "No non-text visual clues exceeded the "
            "configured threshold."
        )

    # Conservative scoring caps:
    # Visual evidence alone cannot support a location claim.
    # Text-derived candidates cannot receive high confidence
    # without independent corroboration.
    if gps_being_used:
        score = max(score, 90)

    elif text_candidates:
        score = min(score, 55)

    else:
        score = min(score, 25)

    score = max(
        0,
        min(int(score), 100),
    )

    return {
        "score": score,
        "label": _confidence_label(score),
        "claim_scope": claim_scope,
        "conclusion": conclusion,
        "reasons": reasons,
        "limitations": limitations,
    }


def build_markdown_report(
    *,
    file_name: str,
    assessment: dict[str, Any],
    gps_available: bool,
    gps_being_used: bool,
    latitude: float | None,
    longitude: float | None,
    ocr_detections: list[dict[str, Any]],
    text_candidates: list[dict[str, Any]],
    visual_findings: list[dict[str, Any]],
) -> str:
    """
    Build a portable Markdown investigation report.
    """
    lines = [
        "# Photo Geolocation Investigation Report",
        "",
        f"Analyzed file: `{file_name}`",
        "",
        "## Assessment",
        "",
        (
            f"- Overall confidence: "
            f"{assessment['score']}/100 "
            f"({assessment['label']})"
        ),
        (
            f"- Supported claim scope: "
            f"{assessment['claim_scope']}"
        ),
        f"- Conclusion: {assessment['conclusion']}",
        "",
        (
            "The confidence score represents evidence strength "
            "inside this application. It is not a calibrated "
            "probability that the proposed location is correct."
        ),
        "",
        "## GPS Evidence",
        "",
    ]

    if (
        gps_being_used
        and latitude is not None
        and longitude is not None
    ):
        lines.extend(
            [
                "- Embedded GPS was included.",
                f"- Latitude: {latitude}",
                f"- Longitude: {longitude}",
            ]
        )

    elif gps_available:
        lines.append(
            "- GPS metadata exists but was excluded from this test."
        )

    else:
        lines.append(
            "- No usable embedded GPS coordinates were found."
        )

    lines.extend(
        [
            "",
            "## OCR Evidence",
            "",
        ]
    )

    if ocr_detections:
        for item in ocr_detections:
            lines.append(
                f"- {item['text']} "
                f"(OCR confidence: "
                f"{float(item['confidence']):.0%})"
            )

    else:
        lines.append(
            "- No readable text detected."
        )

    lines.extend(
        [
            "",
            "## Text-Based Location Candidates",
            "",
        ]
    )

    if text_candidates:
        for index, candidate in enumerate(
            text_candidates,
            start=1,
        ):
            lines.append(
                f"{index}. {candidate['display_name']} "
                f"(matched clue: "
                f"{candidate['matched_query']})"
            )

    else:
        lines.append(
            "- No text-based location candidates generated."
        )

    lines.extend(
        [
            "",
            "## Non-Text Visual Evidence",
            "",
        ]
    )

    if visual_findings:
        for item in visual_findings:
            lines.append(
                f"- {item['category']}: "
                f"{item['label']} "
                f"(similarity: "
                f"{float(item['score']):.0%})"
            )

    else:
        lines.append(
            "- No visual clues exceeded the threshold."
        )

    lines.extend(
        [
            "",
            "## Evidence Supporting the Assessment",
            "",
        ]
    )

    if assessment["reasons"]:
        for reason in assessment["reasons"]:
            lines.append(
                f"- {reason}"
            )

    else:
        lines.append(
            "- No affirmative evidence was available."
        )

    lines.extend(
        [
            "",
            "## Limitations",
            "",
        ]
    )

    if assessment["limitations"]:
        for limitation in assessment["limitations"]:
            lines.append(
                f"- {limitation}"
            )

    else:
        lines.append(
            "- No additional limitations recorded."
        )

    lines.extend(
        [
            "",
            "## Ethical Use",
            "",
            (
                "Use this report only for photographs you own "
                "or have permission to analyze. Do not use it "
                "to identify or publish private residences, "
                "sensitive locations, or another person's "
                "private whereabouts."
            ),
            "",
        ]
    )

    return "\n".join(lines)
