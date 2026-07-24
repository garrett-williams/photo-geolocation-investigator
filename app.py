from __future__ import annotations

from io import BytesIO

import folium
import streamlit as st
from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener
from streamlit_folium import st_folium

from src.exif_utils import extract_location_data
from src.geocoding import (
    reverse_geocode,
    search_location_candidates,
)
from src.ocr_utils import (
    annotate_text_detections,
    build_location_queries,
    create_ocr_reader,
    extract_visible_text,
)

from src.visual_utils import (
    create_visual_classifier,
    extract_visual_clues,
    group_visual_clues,
)

from src.evidence_utils import (
    build_assessment,
    build_markdown_report,
)


register_heif_opener()


st.set_page_config(
    page_title="Photo Geolocation Investigator",
    page_icon="📍",
    layout="wide",
)


@st.cache_resource(show_spinner=False)
def load_ocr_reader():
    """
    Load the OCR model once and reuse it.
    """
    return create_ocr_reader()


@st.cache_resource(show_spinner=False)
def load_visual_classifier():
    """
    Load the CLIP visual classifier once and reuse it.
    """
    return create_visual_classifier()


@st.cache_data(show_spinner=False)
def cached_reverse_geocode(
    latitude: float,
    longitude: float,
) -> dict | None:
    """
    Cache reverse-geocoding results.
    """
    return reverse_geocode(
        latitude,
        longitude,
    )


@st.cache_data(show_spinner=False)
def cached_extract_visible_text(
    image_bytes: bytes,
) -> list[dict]:
    """
    Run OCR on the uploaded image and cache the result.
    """
    image = Image.open(BytesIO(image_bytes))
    image.load()

    corrected_image = ImageOps.exif_transpose(
        image
    ).convert("RGB")

    reader = load_ocr_reader()

    return extract_visible_text(
        corrected_image,
        reader,
    )


@st.cache_data(show_spinner=False)
def cached_candidate_search(
    queries: tuple[str, ...],
) -> list[dict]:
    """
    Cache location searches generated from OCR clues.
    """
    return search_location_candidates(
        list(queries)
    )


@st.cache_data(show_spinner=False)
def cached_extract_visual_clues(
    image_bytes: bytes,
) -> list[dict]:
    """
    Analyze non-text visual characteristics in the image
    and cache the result.
    """
    image = Image.open(
        BytesIO(image_bytes)
    )
    image.load()

    corrected_image = ImageOps.exif_transpose(
        image
    ).convert("RGB")

    classifier = load_visual_classifier()

    return extract_visual_clues(
        corrected_image,
        classifier,
    )


def display_metadata(
    metadata: dict[str, str],
) -> None:
    """
    Display safe EXIF metadata fields.
    """
    if not metadata:
        st.info(
            "No safe descriptive EXIF fields were found."
        )
        return

    for field_name, field_value in metadata.items():
        st.write(
            f"**{field_name}:** {field_value}"
        )


st.title("Photo Geolocation Investigator")

st.caption(
    "Defensive image analysis for photographs you own "
    "or have permission to use."
)


with st.sidebar:
    st.header("Investigation Controls")

    ignore_metadata = st.checkbox(
        "Ignore embedded GPS metadata",
        value=False,
        help=(
            "Enable this to test the image as though "
            "its GPS coordinates were unavailable."
        ),
    )

    st.header("Ethical Use")

    st.write(
        "Use only photographs you own or have "
        "permission to analyze."
    )

    st.write(
        "Do not use this application to identify "
        "private residences or sensitive locations."
    )

    st.write(
        "Do not publish private EXIF coordinates."
    )

    st.write(
        "Treat visual predictions as hypotheses "
        "unless other evidence confirms them."
    )


uploaded_file = st.file_uploader(
    "Upload a photograph",
    type=[
        "jpg",
        "jpeg",
        "png",
        "webp",
        "heic",
        "heif",
    ],
    help=(
        "Upload a JPG, PNG, WebP, HEIC, or HEIF image that you own "
        "or have permission to analyze."
    ),
)


if uploaded_file is None:
    st.info(
        "Upload a photograph to begin the investigation."
    )
    st.stop()


try:
    image_bytes = uploaded_file.getvalue()

    original_image = Image.open(
        BytesIO(image_bytes)
    )

    original_image.load()

except (
    UnidentifiedImageError,
    OSError,
    ValueError,
):
    st.error(
        "The uploaded file could not be opened "
        "as a valid image."
    )
    st.stop()


display_image = ImageOps.exif_transpose(
    original_image.copy()
).convert("RGB")


location_data = extract_location_data(
    original_image
)

gps_available = location_data["gps_present"]

gps_being_used = (
    gps_available
    and not ignore_metadata
)


st.subheader("Uploaded Photograph")

st.image(
    display_image,
    caption=uploaded_file.name,
)


metadata_column, gps_column = st.columns(2)


with metadata_column:
    st.subheader("Metadata")

    if location_data["has_exif"]:
        st.success(
            "EXIF metadata detected."
        )
    else:
        st.warning(
            "No EXIF metadata was detected."
        )

    display_metadata(
        location_data["safe_metadata"]
    )


with gps_column:
    st.subheader("GPS Evidence")

    if gps_available and ignore_metadata:
        st.warning(
            "GPS coordinates exist, but they are "
            "being ignored for this test."
        )

    elif gps_available:
        st.success(
            "Embedded GPS coordinates detected."
        )

        st.write(
            f"**Latitude:** "
            f"{location_data['latitude']}"
        )

        st.write(
            f"**Longitude:** "
            f"{location_data['longitude']}"
        )

        if (
            location_data["altitude_meters"]
            is not None
        ):
            st.write(
                f"**Altitude:** "
                f"{location_data['altitude_meters']} meters"
            )

    else:
        st.warning(
            "No embedded GPS coordinates were detected."
        )


if gps_being_used:
    latitude = location_data["latitude"]
    longitude = location_data["longitude"]

    with st.spinner(
        "Converting coordinates into a readable location..."
    ):
        readable_location = cached_reverse_geocode(
            latitude,
            longitude,
        )

    st.subheader("Metadata Location")

    if readable_location:
        location_fields = {
            "Country": readable_location.get(
                "country"
            ),
            "State or Region": readable_location.get(
                "state"
            ),
            "County": readable_location.get(
                "county"
            ),
            "City": readable_location.get(
                "city"
            ),
            "Area": readable_location.get(
                "suburb"
            ),
            "Road": readable_location.get(
                "road"
            ),
            "Postal Code": readable_location.get(
                "postcode"
            ),
        }

        for field_name, field_value in (
            location_fields.items()
        ):
            if field_value:
                st.write(
                    f"**{field_name}:** "
                    f"{field_value}"
                )

        st.write(
            "**Full OpenStreetMap Result:** "
            f"{readable_location['display_name']}"
        )

    else:
        st.warning(
            "Coordinates were found, but the readable "
            "location could not be retrieved."
        )

    metadata_map = folium.Map(
        location=[
            latitude,
            longitude,
        ],
        zoom_start=16,
        tiles="OpenStreetMap",
    )

    folium.Marker(
        location=[
            latitude,
            longitude,
        ],
        tooltip="Embedded GPS location",
        popup=(
            f"{latitude}, {longitude}"
        ),
    ).add_to(metadata_map)

    st_folium(
        metadata_map,
        width=725,
        height=430,
        key="metadata-map",
    )

    st.caption(
        "Map and location data © "
        "OpenStreetMap contributors."
    )

    st.write(
        "**Confirmed evidence:** "
        "Embedded GPS coordinates exist."
    )

    st.write(
        "**Confidence:** Very high for the "
        "coordinates stored inside the file."
    )

    st.warning(
        "EXIF metadata can be edited. Embedded "
        "coordinates are strong evidence, but they "
        "do not independently prove where the "
        "photograph was taken."
    )


st.divider()

st.subheader("Visible Text Analysis")

st.caption(
    "The first OCR run may take longer because "
    "EasyOCR must download and load its model files."
)


with st.spinner(
    "Reading signs, street names, business names, "
    "and other visible text..."
):
    ocr_detections = cached_extract_visible_text(
        image_bytes
    )


if ocr_detections:
    st.success(
        f"Detected {len(ocr_detections)} "
        "visible text clue(s)."
    )

    annotated_image = annotate_text_detections(
        display_image,
        ocr_detections,
    )

    st.image(
        annotated_image,
        caption="Detected text regions",
    )

    st.write(
        "**Extracted text:**"
    )

    for detection in ocr_detections:
        st.write(
            f"• {detection['text']} "
            f"| OCR confidence: "
            f"{detection['confidence']:.0%}"
        )

else:
    st.warning(
        "No readable text was detected "
        "in this photograph."
    )


location_queries = build_location_queries(
    ocr_detections
)


if location_queries:
    st.write(
        "**Location search clues:**"
    )

    for query in location_queries:
        st.write(
            f"• {query}"
        )

    with st.spinner(
        "Searching for locations matching "
        "the visible text..."
    ):
        text_candidates = cached_candidate_search(
            tuple(location_queries)
        )

else:
    text_candidates = []


st.subheader(
    "Text-Based Location Candidates"
)


if text_candidates:
    st.success(
        f"Generated {len(text_candidates)} "
        "possible location candidate(s)."
    )

    for candidate_number, candidate in enumerate(
        text_candidates,
        start=1,
    ):
        st.write(
            f"**Candidate {candidate_number}:** "
            f"{candidate['display_name']}"
        )

        st.write(
            "**Matched visible clue:** "
            f"`{candidate['matched_query']}`"
        )

        if candidate["country"]:
            st.write(
                f"**Country:** "
                f"{candidate['country']}"
            )

        if candidate["state"]:
            st.write(
                f"**Region:** "
                f"{candidate['state']}"
            )

        if candidate["city"]:
            st.write(
                f"**City:** "
                f"{candidate['city']}"
            )

        st.write("")

    first_candidate = text_candidates[0]

    candidate_map = folium.Map(
        location=[
            first_candidate["latitude"],
            first_candidate["longitude"],
        ],
        zoom_start=5,
        tiles="OpenStreetMap",
    )

    for candidate_number, candidate in enumerate(
        text_candidates,
        start=1,
    ):
        folium.Marker(
            location=[
                candidate["latitude"],
                candidate["longitude"],
            ],
            tooltip=(
                f"Candidate {candidate_number}"
            ),
            popup=(
                f"{candidate['matched_query']}: "
                f"{candidate['display_name']}"
            ),
        ).add_to(candidate_map)

    st_folium(
        candidate_map,
        width=725,
        height=430,
        key="candidate-map",
    )

    st.caption(
        "Map and location data © "
        "OpenStreetMap contributors."
    )

    st.warning(
        "These are search candidates generated "
        "from visible text. They are not confirmed "
        "locations and should not be treated as "
        "exact predictions."
    )

else:
    st.info(
        "The visible text did not produce a "
        "reliable location candidate."
    )


st.divider()

st.subheader("Non-Text Visual Analysis")

st.caption(
    "CLIP compares the photograph against predefined scene "
    "descriptions. These similarity scores are supporting "
    "clues, not proof of a geographic location."
)


visual_findings = []
visual_analysis_error = None

try:
    with st.spinner(
        "Analyzing scene type, terrain, vegetation, roads, "
        "and architecture..."
    ):
        visual_findings = cached_extract_visual_clues(
            image_bytes
        )

except Exception as error:
    visual_analysis_error = str(error)


if visual_analysis_error:
    st.error(
        "The non-text visual analysis could not be completed."
    )

    st.caption(
        visual_analysis_error
    )

elif visual_findings:
    st.success(
        f"Generated {len(visual_findings)} "
        "non-text visual clue(s)."
    )

    grouped_visual_findings = group_visual_clues(
        visual_findings
    )

    for category, category_findings in (
        grouped_visual_findings.items()
    ):
        st.write(
            f"**{category}:**"
        )

        for finding in category_findings:
            st.write(
                f"• {finding['label']} "
                f"| similarity score: "
                f"{finding['score']:.0%}"
            )

else:
    st.info(
        "The visual model did not generate any clues "
        "above the minimum similarity threshold."
    )


st.warning(
    "Visual similarity does not equal geolocation accuracy. "
    "A high score only means that the image resembles a tested "
    "description more than the alternatives in that category."
)


assessment = build_assessment(
    gps_available=gps_available,
    gps_being_used=gps_being_used,
    ignore_metadata=ignore_metadata,
    ocr_detections=ocr_detections,
    text_candidates=text_candidates,
    visual_findings=visual_findings,
)


st.divider()

st.subheader(
    "Current Evidence Assessment"
)


confidence_column, scope_column = st.columns(2)


with confidence_column:
    st.metric(
        "Evidence strength",
        f"{assessment['score']}/100",
        assessment["label"],
    )


with scope_column:
    st.write(
        "**Supported claim scope:**"
    )

    st.write(
        assessment["claim_scope"]
    )


st.progress(
    assessment["score"] / 100
)

st.caption(
    "This score measures the strength of evidence available "
    "to the application. It is not a calibrated probability "
    "that a proposed location is correct."
)

st.write(
    "**Conclusion:**"
)

st.write(
    assessment["conclusion"]
)


with st.expander(
    "Why the app reached this assessment",
    expanded=True,
):
    if assessment["reasons"]:
        for reason in assessment["reasons"]:
            st.write(
                f"• {reason}"
            )

    else:
        st.write(
            "• No affirmative evidence was available."
        )


with st.expander(
    "Limitations and missing evidence",
):
    if assessment["limitations"]:
        for limitation in assessment["limitations"]:
            st.write(
                f"• {limitation}"
            )

    else:
        st.write(
            "• No additional limitations were recorded."
        )


if (
    not gps_being_used
    and not text_candidates
):
    st.warning(
        "Insufficient evidence. Do not claim a city, region, "
        "or exact location from this result."
    )

elif not gps_being_used:
    st.warning(
        "The displayed location is an investigative candidate, "
        "not a verified result. Corroborate it with independent "
        "evidence before making a location claim."
    )


report_markdown = build_markdown_report(
    file_name=uploaded_file.name,
    assessment=assessment,
    gps_available=gps_available,
    gps_being_used=gps_being_used,
    latitude=location_data.get("latitude"),
    longitude=location_data.get("longitude"),
    ocr_detections=ocr_detections,
    text_candidates=text_candidates,
    visual_findings=visual_findings,
)


report_base_name = uploaded_file.name.rsplit(
    ".",
    maxsplit=1,
)[0]


st.download_button(
    label="Download investigation report",
    data=report_markdown,
    file_name=(
        f"{report_base_name}_geolocation_report.md"
    ),
    mime="text/markdown",
)
