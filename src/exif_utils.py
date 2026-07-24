from __future__ import annotations

from typing import Any

from PIL import ExifTags, Image


GPS_IFD_TAG = 34853

SAFE_EXIF_TAGS = {
    "Make",
    "Model",
    "Software",
    "DateTime",
    "DateTimeOriginal",
    "LensMake",
    "LensModel",
    "Orientation",
    "ImageWidth",
    "ImageLength",
}


def _clean_value(value: Any) -> str:
    """Convert an EXIF value into a safe display string."""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace").strip("\x00")

    return str(value)


def _normalize_reference(value: Any) -> str:
    """Normalize GPS direction references such as N, S, E, and W."""
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="ignore")

    return str(value).strip().upper()


def _dms_to_decimal(
    coordinates: Any,
    reference: Any,
) -> float | None:
    """
    Convert degrees, minutes, and seconds into decimal coordinates.
    """
    if not isinstance(coordinates, (tuple, list)):
        return None

    if len(coordinates) != 3:
        return None

    try:
        degrees = float(coordinates[0])
        minutes = float(coordinates[1])
        seconds = float(coordinates[2])
    except (TypeError, ValueError, ZeroDivisionError):
        return None

    decimal_value = degrees + (minutes / 60.0) + (seconds / 3600.0)

    normalized_reference = _normalize_reference(reference)

    if normalized_reference in {"S", "W"}:
        decimal_value *= -1

    return round(decimal_value, 7)


def extract_location_data(image: Image.Image) -> dict[str, Any]:
    """
    Extract safe EXIF fields and embedded GPS coordinates from an image.
    """
    result: dict[str, Any] = {
        "has_exif": False,
        "gps_present": False,
        "safe_metadata": {},
        "latitude": None,
        "longitude": None,
        "altitude_meters": None,
    }

    try:
        exif_data = image.getexif()
    except (AttributeError, OSError, ValueError):
        return result

    if not exif_data:
        return result

    result["has_exif"] = True

    safe_metadata: dict[str, str] = {}

    for tag_id, value in exif_data.items():
        tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))

        if tag_name in SAFE_EXIF_TAGS:
            safe_metadata[tag_name] = _clean_value(value)

    result["safe_metadata"] = safe_metadata

    try:
        gps_ifd = exif_data.get_ifd(GPS_IFD_TAG)
    except (AttributeError, KeyError, TypeError, ValueError):
        gps_ifd = {}

    if not gps_ifd:
        return result

    gps_data = {
        ExifTags.GPSTAGS.get(tag_id, str(tag_id)): value
        for tag_id, value in gps_ifd.items()
    }

    latitude = _dms_to_decimal(
        gps_data.get("GPSLatitude"),
        gps_data.get("GPSLatitudeRef"),
    )

    longitude = _dms_to_decimal(
        gps_data.get("GPSLongitude"),
        gps_data.get("GPSLongitudeRef"),
    )

    if latitude is None or longitude is None:
        return result

    result["latitude"] = latitude
    result["longitude"] = longitude
    result["gps_present"] = True

    altitude = gps_data.get("GPSAltitude")

    if altitude is not None:
        try:
            altitude_value = float(altitude)
            altitude_reference = gps_data.get("GPSAltitudeRef", 0)

            if isinstance(altitude_reference, bytes):
                altitude_reference = int.from_bytes(
                    altitude_reference,
                    byteorder="big",
                )

            if int(altitude_reference) == 1:
                altitude_value *= -1

            result["altitude_meters"] = round(altitude_value, 2)
        except (TypeError, ValueError, ZeroDivisionError):
            result["altitude_meters"] = None

    return result
