from __future__ import annotations

from typing import Any

from PIL import Image
from transformers import pipeline


MODEL_NAME = "openai/clip-vit-base-patch32"


VISUAL_LABEL_GROUPS = {
    "Scene Type": [
        "an urban city street",
        "a suburban neighborhood",
        "a rural landscape",
        "a mountainous landscape",
        "a desert landscape",
        "a forest landscape",
        "a coastal landscape",
        "an airport or aviation facility",
        "a university campus",
        "an industrial area",
    ],
    "Terrain": [
        "rocky mountain terrain",
        "high desert terrain",
        "flat plains",
        "rolling hills",
        "coastal terrain",
        "dense forest terrain",
        "snow-covered terrain",
    ],
    "Vegetation": [
        "arid desert vegetation",
        "pine forest vegetation",
        "tropical vegetation",
        "temperate deciduous vegetation",
        "grassland vegetation",
        "Mediterranean scrub vegetation",
        "very little visible vegetation",
    ],
    "Road Environment": [
        "North American road design",
        "European road design",
        "left-hand traffic road design",
        "an unpaved rural road",
        "no road clearly visible",
    ],
    "Architecture": [
        "Southwestern adobe architecture",
        "modern North American architecture",
        "historic European architecture",
        "Mediterranean architecture",
        "East Asian architecture",
        "Latin American architecture",
        "Middle Eastern architecture",
        "no distinctive architecture visible",
    ],
}


def create_visual_classifier():
    """
    Load a CLIP zero-shot image-classification pipeline.

    CPU mode is used for predictable Windows compatibility.
    """
    return pipeline(
        task="zero-shot-image-classification",
        model=MODEL_NAME,
        device=-1,
    )


def extract_visual_clues(
    image: Image.Image,
    classifier: Any,
    top_results_per_group: int = 2,
    minimum_score: float = 0.20,
) -> list[dict[str, Any]]:
    """
    Compare an image against predefined visual clue descriptions.

    The scores represent similarity between the image and the
    candidate descriptions. They are not geographic proof.
    """
    rgb_image = image.convert("RGB")

    findings: list[dict[str, Any]] = []

    for category, candidate_labels in VISUAL_LABEL_GROUPS.items():
        results = classifier(
            rgb_image,
            candidate_labels=candidate_labels,
        )

        for rank, result in enumerate(
            results[:top_results_per_group],
            start=1,
        ):
            score = float(result["score"])

            if score < minimum_score:
                continue

            findings.append(
                {
                    "category": category,
                    "label": str(result["label"]),
                    "score": round(score, 3),
                    "rank": rank,
                }
            )

    return findings


def group_visual_clues(
    findings: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """
    Organize visual findings by category for display.
    """
    grouped_findings: dict[
        str,
        list[dict[str, Any]],
    ] = {}

    for finding in findings:
        category = finding["category"]

        if category not in grouped_findings:
            grouped_findings[category] = []

        grouped_findings[category].append(finding)

    return grouped_findings
