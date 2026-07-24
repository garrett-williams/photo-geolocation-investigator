from __future__ import annotations

import re
from typing import Any

import easyocr
import numpy as np
from PIL import Image, ImageDraw


IGNORED_TEXT = {
    "stop",
    "open",
    "closed",
    "exit",
    "enter",
    "entrance",
    "parking",
    "push",
    "pull",
    "welcome",
    "warning",
    "caution",
    "restroom",
    "restrooms",
    "men",
    "women",
    "one way",
    "no parking",
}


def create_ocr_reader() -> easyocr.Reader:
    """
    Load the English OCR model in CPU mode.
    """
    return easyocr.Reader(
        ["en"],
        gpu=False,
    )


def extract_visible_text(
    image: Image.Image,
    reader: easyocr.Reader,
) -> list[dict[str, Any]]:
    """
    Detect visible English text and return its confidence and position.
    """
    rgb_image = image.convert("RGB")
    image_array = np.array(rgb_image)

    raw_results = reader.readtext(
        image_array,
        detail=1,
        paragraph=False,
    )

    detections: list[dict[str, Any]] = []

    for bounding_box, text, confidence in raw_results:
        cleaned_text = " ".join(str(text).split())

        if not cleaned_text:
            continue

        if float(confidence) < 0.30:
            continue

        if len(cleaned_text) < 3:
            continue

        if cleaned_text.isdigit():
            continue

        detections.append(
            {
                "text": cleaned_text,
                "confidence": round(float(confidence), 3),
                "bounding_box": bounding_box,
            }
        )

    return sorted(
        detections,
        key=lambda item: item["confidence"],
        reverse=True,
    )


def build_location_queries(
    detections: list[dict[str, Any]],
    max_queries: int = 5,
) -> list[str]:
    """
    Convert useful OCR results into possible geolocation search queries.
    """
    useful_text: list[str] = []

    for detection in detections:
        text = detection["text"].strip()
        confidence = detection["confidence"]

        normalized_text = re.sub(
            r"[^A-Za-z0-9&.'\-\s]",
            "",
            text,
        ).strip()

        if confidence < 0.30:
            continue

        if len(normalized_text) < 3:
            continue

        if normalized_text.isdigit():
            continue

        if normalized_text.lower() in IGNORED_TEXT:
            continue

        if normalized_text.lower() not in {
            existing.lower() for existing in useful_text
        }:
            useful_text.append(normalized_text)

    queries: list[str] = []

    if len(useful_text) >= 2:
        combined_query = f"{useful_text[0]} {useful_text[1]}"
        queries.append(combined_query)

    for text in useful_text:
        if text not in queries:
            queries.append(text)

        if len(queries) >= max_queries:
            break

    return queries[:max_queries]


def annotate_text_detections(
    image: Image.Image,
    detections: list[dict[str, Any]],
) -> Image.Image:
    """
    Draw boxes around OCR detections for visual inspection.
    """
    annotated_image = image.convert("RGB").copy()
    drawing = ImageDraw.Draw(annotated_image)

    for detection in detections:
        bounding_box = detection["bounding_box"]
        text = detection["text"]
        confidence = detection["confidence"]

        points = [
            (int(point[0]), int(point[1]))
            for point in bounding_box
        ]

        drawing.line(
            points + [points[0]],
            fill="red",
            width=4,
        )

        label_x = min(point[0] for point in points)
        label_y = max(
            0,
            min(point[1] for point in points) - 16,
        )

        drawing.text(
            (label_x, label_y),
            f"{text} ({confidence:.0%})",
            fill="red",
        )

    return annotated_image
