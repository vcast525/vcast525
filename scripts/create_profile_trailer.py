from __future__ import annotations

import math
from pathlib import Path
from typing import Final

import cairosvg
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parent.parent
IMAGES_DIRECTORY: Final[Path] = PROJECT_ROOT / "assets" / "images"
TRAILER_DIRECTORY: Final[Path] = PROJECT_ROOT / "assets" / "trailer"
FRAMES_DIRECTORY: Final[Path] = TRAILER_DIRECTORY / "frames"

OUTPUT_GIF: Final[Path] = (
    TRAILER_DIRECTORY / "github-profile-trailer.gif"
)


# ============================================================
# MASTER TRAILER FORMAT — MATCHES ACT III
# ============================================================

FRAME_WIDTH: Final[int] = 1200
FRAME_HEIGHT: Final[int] = 800

SCENE_DURATION_MS: Final[int] = 3200
TRANSITION_DURATION_MS: Final[int] = 85
PROLOGUE_FRAME_DURATION_MS: Final[int] = 95

BACKGROUND_COLOR: Final[tuple[int, int, int]] = (15, 16, 21)
BLACK: Final[tuple[int, int, int]] = (0, 0, 0)
WHITE: Final[tuple[int, int, int]] = (255, 255, 255)

# Deep burgundy based on the original opening slide.
CURTAIN_NEAR_BLACK: Final[tuple[int, int, int]] = (26, 0, 3)
CURTAIN_DEEP: Final[tuple[int, int, int]] = (49, 1, 7)
CURTAIN_BASE: Final[tuple[int, int, int]] = (74, 2, 11)
CURTAIN_MID: Final[tuple[int, int, int]] = (91, 8, 20)
CURTAIN_HIGHLIGHT: Final[tuple[int, int, int]] = (112, 18, 31)

GOLD_DARK: Final[tuple[int, int, int]] = (132, 92, 28)
GOLD: Final[tuple[int, int, int]] = (211, 169, 66)
GOLD_LIGHT: Final[tuple[int, int, int]] = (241, 218, 132)

SEARCHLIGHT_COLOR: Final[tuple[int, int, int]] = (255, 239, 183)
PROJECTOR_COLOR: Final[tuple[int, int, int]] = (221, 246, 255)

FILM_BLACK: Final[tuple[int, int, int]] = (18, 20, 27)
FILM_GRAY: Final[tuple[int, int, int]] = (64, 68, 81)


# ============================================================
# SOURCE SCENES
# ============================================================

SCENES = [

    "opening-credits-hero.svg",
    "feature-presentation-v2.svg",
    "production-architecture-v2.svg",
    "technical-repertoire-v2.svg",
    "selected-productions-v2.svg",
    "box-office-v2.svg",
]


# ============================================================
# DIRECTORY SETUP
# ============================================================

def create_output_directories() -> None:
    """Create folders required by the trailer generator."""

    TRAILER_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    FRAMES_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )


# ============================================================
# GENERAL HELPERS
# ============================================================

def clamp(
    value: int,
    minimum: int,
    maximum: int,
) -> int:
    """Restrict an integer to a defined range."""

    return max(
        minimum,
        min(value, maximum),
    )


def adjust_brightness(
    image: Image.Image,
    factor: float,
) -> Image.Image:
    """Return a brightness-adjusted copy."""

    return ImageEnhance.Brightness(
        image
    ).enhance(factor)


def adjust_contrast(
    image: Image.Image,
    factor: float,
) -> Image.Image:
    """Return a contrast-adjusted copy."""

    return ImageEnhance.Contrast(
        image
    ).enhance(factor)


def blend_frames(
    first: Image.Image,
    second: Image.Image,
    steps: int,
) -> list[Image.Image]:
    """Generate intermediate blended frames."""

    frames: list[Image.Image] = []

    for step in range(1, steps + 1):
        alpha = step / (steps + 1)

        frames.append(
            Image.blend(
                first,
                second,
                alpha,
            )
        )

    return frames


def get_font(
    size: int,
    bold: bool = False,
    serif: bool = False,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a common macOS font with a safe fallback."""

    if serif and bold:
        candidates = [
            "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
            "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
        ]
    elif serif:
        candidates = [
            "/System/Library/Fonts/Supplemental/Georgia.ttf",
            "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
        ]
    elif bold:
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    else:
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]

    for candidate in candidates:
        font_path = Path(candidate)

        if not font_path.exists():
            continue

        try:
            return ImageFont.truetype(
                str(font_path),
                size=size,
            )
        except (OSError, ValueError):
            continue

    return ImageFont.load_default()


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    y_position: int,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: tuple[int, int, int, int],
    spacing: int = 0,
) -> None:
    """Draw centered text with optional manual letter spacing."""

    if spacing <= 0:
        bounds = draw.textbbox(
            (0, 0),
            text,
            font=font,
        )

        text_width = bounds[2] - bounds[0]

        draw.text(
            (
                (FRAME_WIDTH - text_width) // 2,
                y_position,
            ),
            text,
            font=font,
            fill=fill,
        )

        return

    widths: list[int] = []

    for character in text:
        bounds = draw.textbbox(
            (0, 0),
            character,
            font=font,
        )

        widths.append(
            bounds[2] - bounds[0]
        )

    total_width = sum(widths)

    if len(text) > 1:
        total_width += spacing * (len(text) - 1)

    x_position = (FRAME_WIDTH - total_width) // 2

    for character, character_width in zip(
        text,
        widths,
        strict=True,
    ):
        draw.text(
            (x_position, y_position),
            character,
            font=font,
            fill=fill,
        )

        x_position += character_width + spacing


# ============================================================
# SVG CONVERSION AND STANDARDIZATION
# ============================================================

def convert_svg_to_png(
    svg_path: Path,
    png_path: Path,
) -> None:
    """
    Render every SVG directly into the same 1200 × 860 viewport.

    CairoSVG scales each source SVG to the same outside dimensions,
    matching the dimensions of Act III.
    """

    cairosvg.svg2png(
        url=str(svg_path),
        write_to=str(png_path),
        output_width=FRAME_WIDTH,
        output_height=FRAME_HEIGHT,
    )


def normalize_scene(
    image: Image.Image,
) -> Image.Image:
    """
    Force every rendered scene into the exact same projection frame.

    All scenes use the same dimensions, RGB mode, and screen position.
    """

    scene = image.convert("RGB")

    if scene.size != (FRAME_WIDTH, FRAME_HEIGHT):
        scene = scene.resize(
            (FRAME_WIDTH, FRAME_HEIGHT),
            Image.Resampling.LANCZOS,
        )

    canvas = Image.new(
        "RGB",
        (FRAME_WIDTH, FRAME_HEIGHT),
        BACKGROUND_COLOR,
    )

    canvas.paste(
        scene,
        (0, 0),
    )

    return canvas


# ============================================================
# CLOSED BURGUNDY CURTAIN
# ============================================================

def draw_curtain_folds(
    overlay: Image.Image,
) -> None:
    """Draw deep burgundy velvet folds."""

    draw = ImageDraw.Draw(overlay)

    draw.rectangle(
        (0, 0, FRAME_WIDTH, FRAME_HEIGHT),
        fill=(*CURTAIN_BASE, 255),
    )

    fold_spacing = 58

    for x_position in range(
        -50,
        FRAME_WIDTH + fold_spacing,
        fold_spacing,
    ):
        draw.polygon(
            [
                (x_position, 0),
                (x_position + 27, 0),
                (x_position - 10, FRAME_HEIGHT),
                (x_position - 45, FRAME_HEIGHT),
            ],
            fill=(*CURTAIN_NEAR_BLACK, 225),
        )

        draw.polygon(
            [
                (x_position + 10, 0),
                (x_position + 28, 0),
                (x_position - 8, FRAME_HEIGHT),
                (x_position - 23, FRAME_HEIGHT),
            ],
            fill=(*CURTAIN_DEEP, 225),
        )

        draw.polygon(
            [
                (x_position + 25, 0),
                (x_position + 39, 0),
                (x_position + 8, FRAME_HEIGHT),
                (x_position - 5, FRAME_HEIGHT),
            ],
            fill=(*CURTAIN_HIGHLIGHT, 86),
        )

        draw.line(
            (
                x_position + 14,
                0,
                x_position - 18,
                FRAME_HEIGHT,
            ),
            fill=(*CURTAIN_MID, 125),
            width=7,
        )

    center_x = FRAME_WIDTH // 2

    draw.rectangle(
        (
            center_x - 6,
            0,
            center_x + 6,
            FRAME_HEIGHT,
        ),
        fill=(*CURTAIN_NEAR_BLACK, 255),
    )

def draw_curtain_valance(
    overlay: Image.Image,
) -> None:
    """Draw the scalloped upper theater valance."""

    draw = ImageDraw.Draw(overlay)

    draw.rectangle(
        (0, 0, FRAME_WIDTH, 75),
        fill=(*CURTAIN_NEAR_BLACK, 255),
    )

    scallop_width = 155
    valance_height = 150

    for x_position in range(
        -30,
        FRAME_WIDTH + scallop_width,
        scallop_width,
    ):
        draw.ellipse(
            (
                x_position,
                12,
                x_position + scallop_width,
                valance_height,
            ),
            fill=(*CURTAIN_DEEP, 255),
        )

        draw.ellipse(
            (
                x_position + 18,
                20,
                x_position + scallop_width - 18,
                valance_height - 8,
            ),
            fill=(*CURTAIN_BASE, 175),
        )

        draw.arc(
            (
                x_position,
                18,
                x_position + scallop_width,
                valance_height + 8,
            ),
            start=5,
            end=175,
            fill=(*GOLD_DARK, 220),
            width=4,
        )

    draw.line(
        (0, 126, FRAME_WIDTH, 126),
        fill=(*GOLD, 220),
        width=4,
    )


def create_closed_curtain_base() -> Image.Image:
    """Create the full closed-curtain image."""

    overlay = Image.new(
        "RGBA",
        (FRAME_WIDTH, FRAME_HEIGHT),
        (0, 0, 0, 255),
    )

    draw_curtain_folds(overlay)
    draw_curtain_valance(overlay)

    return overlay.convert("RGB")


# ============================================================
# PREMIERE SEARCHLIGHTS
# ============================================================

def create_light_beam_polygon(
    origin_x: int,
    origin_y: int,
    target_x: int,
    target_y: int,
    base_width: int,
    target_width: int,
) -> list[tuple[int, int]]:
    """Build one four-point light beam."""

    delta_x = target_x - origin_x
    delta_y = target_y - origin_y

    distance = max(
        math.hypot(delta_x, delta_y),
        1.0,
    )

    perpendicular_x = -delta_y / distance
    perpendicular_y = delta_x / distance

    return [
        (
            int(origin_x + perpendicular_x * base_width),
            int(origin_y + perpendicular_y * base_width),
        ),
        (
            int(target_x + perpendicular_x * target_width),
            int(target_y + perpendicular_y * target_width),
        ),
        (
            int(target_x - perpendicular_x * target_width),
            int(target_y - perpendicular_y * target_width),
        ),
        (
            int(origin_x - perpendicular_x * base_width),
            int(origin_y - perpendicular_y * base_width),
        ),
    ]


def draw_searchlights(
    frame: Image.Image,
    progress: float,
    intensity: float = 1.0,
) -> None:
    """Draw four continuously moving premiere lights."""

    overlay = Image.new(
        "RGBA",
        (FRAME_WIDTH, FRAME_HEIGHT),
        (0, 0, 0, 0),
    )

    draw = ImageDraw.Draw(overlay)

    center_x = FRAME_WIDTH // 2

    sweeps = [
        math.sin(progress * math.tau),
        math.sin(progress * math.tau + 1.6),
        math.sin(progress * math.tau + 3.1),
        math.sin(progress * math.tau + 4.7),
    ]

    beams = [
        (
            72,
            FRAME_HEIGHT - 24,
            int(center_x - 290 + sweeps[0] * 165),
            180,
            18,
            95,
        ),
        (
            260,
            FRAME_HEIGHT - 20,
            int(center_x - 70 + sweeps[1] * 190),
            120,
            17,
            90,
        ),
        (
            FRAME_WIDTH - 260,
            FRAME_HEIGHT - 20,
            int(center_x + 70 + sweeps[2] * 190),
            120,
            17,
            90,
        ),
        (
            FRAME_WIDTH - 72,
            FRAME_HEIGHT - 24,
            int(center_x + 290 + sweeps[3] * 165),
            180,
            18,
            95,
        ),
    ]

    beam_alpha = clamp(
        int(46 * intensity),
        0,
        255,
    )

    line_alpha = clamp(
        int(58 * intensity),
        0,
        255,
    )

    source_alpha = clamp(
        int(190 * intensity),
        0,
        255,
    )

    for beam in beams:
        polygon = create_light_beam_polygon(
            origin_x=beam[0],
            origin_y=beam[1],
            target_x=beam[2],
            target_y=beam[3],
            base_width=beam[4],
            target_width=beam[5],
        )

        draw.polygon(
            polygon,
            fill=(*SEARCHLIGHT_COLOR, beam_alpha),
        )

        draw.line(
            (
                beam[0],
                beam[1],
                beam[2],
                beam[3],
            ),
            fill=(*SEARCHLIGHT_COLOR, line_alpha),
            width=8,
        )

        draw.ellipse(
            (
                beam[0] - 18,
                beam[1] - 14,
                beam[0] + 18,
                beam[1] + 14,
            ),
            fill=(*GOLD_LIGHT, source_alpha),
        )

    overlay = overlay.filter(
        ImageFilter.GaussianBlur(radius=15)
    )

    frame.paste(
        overlay,
        (0, 0),
        overlay,
    )


# ============================================================
# CURTAIN PROLOGUE
# ============================================================

def draw_prologue_text(
    frame: Image.Image,
    opacity: int,
) -> None:
    """Draw the opening theatrical announcement."""

    overlay = Image.new(
        "RGBA",
        (FRAME_WIDTH, FRAME_HEIGHT),
        (0, 0, 0, 0),
    )

    draw = ImageDraw.Draw(overlay)

    small_font = get_font(
        20,
        bold=True,
    )

    title_font = get_font(
        40,
        bold=True,
        serif=True,
    )

    subtitle_font = get_font(
        22,
    )

    draw_centered_text(
        draw=draw,
        text="A CASTILLO ENGINEERING PRODUCTION",
        y_position=304,
        font=small_font,
        fill=(*GOLD_LIGHT, opacity),
        spacing=4,
    )

    draw.line(
        (330, 357, 515, 357),
        fill=(*GOLD, opacity),
        width=2,
    )

    draw.line(
        (685, 357, 870, 357),
        fill=(*GOLD, opacity),
        width=2,
    )

    draw.polygon(
        [
            (600, 347),
            (610, 357),
            (600, 367),
            (590, 357),
        ],
        fill=(*GOLD_LIGHT, opacity),
    )

    draw_centered_text(
        draw=draw,
        text="PLEASE TAKE YOUR SEATS",
        y_position=391,
        font=title_font,
        fill=(255, 248, 223, opacity),
        spacing=2,
    )

    draw_centered_text(
        draw=draw,
        text="THE FEATURE PRESENTATION IS ABOUT TO BEGIN",
        y_position=466,
        font=subtitle_font,
        fill=(224, 225, 231, opacity),
        spacing=3,
    )

    frame.paste(
        overlay,
        (0, 0),
        overlay,
    )


def calculate_prologue_text_opacity(
    progress: float,
) -> int:
    """Fade the text while lights continue moving."""

    if progress < 0.20:
        opacity = int(
            255 * (progress / 0.20)
        )
    elif progress < 0.76:
        opacity = 255
    else:
        opacity = int(
            255 * ((1.0 - progress) / 0.24)
        )

    return clamp(
        opacity,
        0,
        255,
    )


def create_curtain_prologue(
    steps: int = 44,
) -> tuple[list[Image.Image], list[int]]:
    """Create a continuous, non-freezing curtain prologue."""

    frames: list[Image.Image] = []
    durations: list[int] = []

    base_curtain = create_closed_curtain_base()

    for step in range(steps):
        progress = step / max(
            steps - 1,
            1,
        )

        frame = base_curtain.copy()

        draw_searchlights(
            frame=frame,
            progress=progress,
        )

        draw_prologue_text(
            frame=frame,
            opacity=calculate_prologue_text_opacity(
                progress
            ),
        )

        frames.append(frame)
        durations.append(
            PROLOGUE_FRAME_DURATION_MS
        )

    return frames, durations


# ============================================================
# OUTWARD-OPENING CURTAIN
# ============================================================

def create_curtain_panel_mask(
    side: str,
    opening_progress: float,
) -> Image.Image:
    """Create one gathered side-curtain mask."""

    mask = Image.new(
        "L",
        (FRAME_WIDTH, FRAME_HEIGHT),
        0,
    )

    draw = ImageDraw.Draw(mask)

    half_width = FRAME_WIDTH // 2

    remaining_width = int(
        half_width * (1 - opening_progress)
    )

    gather_bulge = int(
        66 * math.sin(
            opening_progress * math.pi
        )
    )

    proportional_points = [
        0.13,
        0.27,
        0.41,
        0.56,
        0.71,
        0.86,
    ]

    y_positions = [
        int(FRAME_HEIGHT * point)
        for point in proportional_points
    ]

    if side == "left":
        inner_x = remaining_width

        polygon = [
            (0, 0),
            (inner_x, 0),
            (inner_x + gather_bulge, y_positions[0]),
            (inner_x - 12, y_positions[1]),
            (inner_x + gather_bulge, y_positions[2]),
            (inner_x - 8, y_positions[3]),
            (inner_x + gather_bulge, y_positions[4]),
            (inner_x - 4, y_positions[5]),
            (
                inner_x + gather_bulge // 2,
                FRAME_HEIGHT,
            ),
            (0, FRAME_HEIGHT),
        ]
    else:
        inner_x = FRAME_WIDTH - remaining_width

        polygon = [
            (FRAME_WIDTH, 0),
            (inner_x, 0),
            (inner_x - gather_bulge, y_positions[0]),
            (inner_x + 12, y_positions[1]),
            (inner_x - gather_bulge, y_positions[2]),
            (inner_x + 8, y_positions[3]),
            (inner_x - gather_bulge, y_positions[4]),
            (inner_x + 4, y_positions[5]),
            (
                inner_x - gather_bulge // 2,
                FRAME_HEIGHT,
            ),
            (FRAME_WIDTH, FRAME_HEIGHT),
        ]

    draw.polygon(
        polygon,
        fill=255,
    )

    return mask


def create_opening_curtain_frame(
    revealed_scene: Image.Image,
    opening_progress: float,
    light_progress: float,
) -> Image.Image:
    """Place moving curtains over the opening-credit scene."""

    frame = adjust_brightness(
        revealed_scene,
        0.62 + 0.38 * opening_progress,
    )

    closed_curtain = create_closed_curtain_base()

    for side in ("left", "right"):
        panel_mask = create_curtain_panel_mask(
            side=side,
            opening_progress=opening_progress,
        )

        frame.paste(
            closed_curtain,
            (0, 0),
            panel_mask,
        )

    light_intensity = max(
        0.0,
        1.0 - opening_progress * 1.35,
    )

    if light_intensity > 0:
        draw_searchlights(
            frame=frame,
            progress=light_progress,
            intensity=light_intensity,
        )

    return frame


def create_outward_curtain_opening(
    revealed_scene: Image.Image,
    steps: int = 26,
) -> list[Image.Image]:
    """Open the curtain outward smoothly."""

    frames: list[Image.Image] = []

    for step in range(steps + 1):
        progress = step / steps

        eased_progress = 1 - (
            (1 - progress) ** 3
        )

        frames.append(
            create_opening_curtain_frame(
                revealed_scene=revealed_scene,
                opening_progress=eased_progress,
                light_progress=(
                    1.0 + progress * 0.42
                ) % 1.0,
            )
        )

    return frames


# ============================================================
# TRANSITION 1 — FILM-STRIP WIPE
# ============================================================

def create_film_reel_wipe(
    current_scene: Image.Image,
    next_scene: Image.Image,
    steps: int = 16,
) -> list[Image.Image]:
    """Move a vertical film strip from left to right."""

    frames: list[Image.Image] = []

    for step in range(1, steps + 1):
        progress = step / steps
        wipe_x = int(
            FRAME_WIDTH * (progress ** 0.82)
        )

        frame = current_scene.copy()

        frame.paste(
            next_scene.crop(
                (0, 0, wipe_x, FRAME_HEIGHT)
            ),
            (0, 0),
        )

        draw = ImageDraw.Draw(frame)

        strip_width = 78

        strip_left = clamp(
            wipe_x - strip_width // 2,
            0,
            FRAME_WIDTH,
        )

        strip_right = clamp(
            wipe_x + strip_width // 2,
            0,
            FRAME_WIDTH,
        )

        draw.rectangle(
            (
                strip_left,
                0,
                strip_right,
                FRAME_HEIGHT,
            ),
            fill=FILM_BLACK,
        )

        draw.line(
            (
                strip_left,
                0,
                strip_left,
                FRAME_HEIGHT,
            ),
            fill=GOLD_DARK,
            width=3,
        )

        draw.line(
            (
                strip_right,
                0,
                strip_right,
                FRAME_HEIGHT,
            ),
            fill=GOLD_DARK,
            width=3,
        )

        for y_position in range(
            16,
            FRAME_HEIGHT,
            58,
        ):
            draw.rounded_rectangle(
                (
                    strip_left + 10,
                    y_position,
                    strip_right - 10,
                    y_position + 27,
                ),
                radius=4,
                fill=FILM_GRAY,
            )

        frames.append(frame)

    frames.append(next_scene.copy())

    return frames


# ============================================================
# TRANSITION 2 — HORIZONTAL CINEMA SHUTTER
# ============================================================

def create_horizontal_shutter_transition(
    current_scene: Image.Image,
    next_scene: Image.Image,
    steps: int = 22,
) -> list[Image.Image]:
    """
    Reveal the next scene outward from the horizontal center.

    The transition resembles a cinematic projector shutter opening
    from the middle without moving either scene vertically.
    """

    frames: list[Image.Image] = []

    center_y = FRAME_HEIGHT // 2

    for step in range(steps + 1):
        progress = step / steps

        eased_progress = (
            1 - math.cos(progress * math.pi)
        ) / 2

        reveal_half_height = int(
            center_y * eased_progress
        )

        top_boundary = center_y - reveal_half_height
        bottom_boundary = center_y + reveal_half_height

        mask = Image.new(
            "L",
            (FRAME_WIDTH, FRAME_HEIGHT),
            0,
        )

        draw_mask = ImageDraw.Draw(mask)

        draw_mask.rectangle(
            (
                0,
                top_boundary,
                FRAME_WIDTH,
                bottom_boundary,
            ),
            fill=255,
        )

        mask = mask.filter(
            ImageFilter.GaussianBlur(radius=10)
        )

        darkened_current = adjust_brightness(
            current_scene,
            1.0 - 0.18 * eased_progress,
        )

        frame = Image.composite(
            next_scene,
            darkened_current,
            mask,
        )

        overlay = Image.new(
            "RGBA",
            (FRAME_WIDTH, FRAME_HEIGHT),
            (0, 0, 0, 0),
        )

        draw_overlay = ImageDraw.Draw(overlay)

        glow_opacity = clamp(
            int(
                115
                * math.sin(progress * math.pi)
            ),
            0,
            255,
        )

        if reveal_half_height > 0:
            draw_overlay.line(
                (
                    0,
                    top_boundary,
                    FRAME_WIDTH,
                    top_boundary,
                ),
                fill=(*PROJECTOR_COLOR, glow_opacity),
                width=5,
            )

            draw_overlay.line(
                (
                    0,
                    bottom_boundary,
                    FRAME_WIDTH,
                    bottom_boundary,
                ),
                fill=(*PROJECTOR_COLOR, glow_opacity),
                width=5,
            )

        overlay = overlay.filter(
            ImageFilter.GaussianBlur(radius=12)
        )

        frame.paste(
            overlay,
            (0, 0),
            overlay,
        )

        frames.append(frame)

    frames.extend(
        [
            next_scene.copy(),
            next_scene.copy(),
        ]
    )

    return frames

# ============================================================
# TRANSITION 3 — CINEMATIC OPTICAL DISSOLVE
# ============================================================

def create_optical_dissolve_transition(
    current_scene: Image.Image,
    next_scene: Image.Image,
    steps: int = 22,
) -> list[Image.Image]:
    """
    Cross-dissolve between two scenes with a subtle optical bloom.

    The scenes remain locked in the same position, preserving the
    shared Act title alignment and standardized cinema frame.
    """

    frames: list[Image.Image] = []

    for step in range(steps + 1):
        progress = step / steps

        eased_progress = (
            1 - math.cos(progress * math.pi)
        ) / 2

        current_blur = (
            3.5
            * math.sin(progress * math.pi)
        )

        next_blur = (
            3.5
            * math.sin((1 - progress) * math.pi)
        )

        current_frame = current_scene.filter(
            ImageFilter.GaussianBlur(
                radius=current_blur
            )
        )

        next_frame = next_scene.filter(
            ImageFilter.GaussianBlur(
                radius=next_blur
            )
        )

        frame = Image.blend(
            current_frame,
            next_frame,
            eased_progress,
        )

        bloom_strength = (
            math.sin(progress * math.pi)
            * 0.10
        )

        if bloom_strength > 0:
            bloom = Image.new(
                "RGB",
                (FRAME_WIDTH, FRAME_HEIGHT),
                (38, 43, 52),
            )

            frame = Image.blend(
                frame,
                bloom,
                bloom_strength,
            )

        frames.append(frame)

    frames.extend(
        [
            next_scene.copy(),
            next_scene.copy(),
        ]
    )

    return frames

# ============================================================
# TRANSITION 4 — MECHANICAL IRIS
# ============================================================

def create_iris_mask(
    radius: int,
) -> Image.Image:
    """Create a circular camera-aperture mask."""

    mask = Image.new(
        "L",
        (FRAME_WIDTH, FRAME_HEIGHT),
        0,
    )

    draw = ImageDraw.Draw(mask)

    center_x = FRAME_WIDTH // 2
    center_y = FRAME_HEIGHT // 2

    draw.ellipse(
        (
            center_x - radius,
            center_y - radius,
            center_x + radius,
            center_y + radius,
        ),
        fill=255,
    )

    return mask.filter(
        ImageFilter.GaussianBlur(radius=5)
    )


def draw_iris_blades(
    frame: Image.Image,
    radius: int,
    opacity: int,
) -> None:
    """Draw subtle aperture-blade edges."""

    overlay = Image.new(
        "RGBA",
        (FRAME_WIDTH, FRAME_HEIGHT),
        (0, 0, 0, 0),
    )

    draw = ImageDraw.Draw(overlay)

    center_x = FRAME_WIDTH // 2
    center_y = FRAME_HEIGHT // 2

    blade_count = 10

    for blade_index in range(blade_count):
        angle = (
            blade_index
            / blade_count
            * math.tau
        )

        inner_x = int(
            center_x
            + radius * 0.72 * math.cos(angle)
        )

        inner_y = int(
            center_y
            + radius * 0.72 * math.sin(angle)
        )

        outer_angle = angle + 0.55

        outer_x = int(
            center_x
            + radius * 1.12 * math.cos(outer_angle)
        )

        outer_y = int(
            center_y
            + radius * 1.12 * math.sin(outer_angle)
        )

        draw.line(
            (
                inner_x,
                inner_y,
                outer_x,
                outer_y,
            ),
            fill=(122, 127, 140, opacity),
            width=5,
        )

    frame.paste(
        overlay,
        (0, 0),
        overlay,
    )


def create_iris_transition(
    current_scene: Image.Image,
    next_scene: Image.Image,
    steps: int = 18,
) -> list[Image.Image]:
    """Close and reopen a mechanical aperture."""

    frames: list[Image.Image] = []

    max_radius = int(
        math.hypot(
            FRAME_WIDTH,
            FRAME_HEIGHT,
        )
    )

    black_frame = Image.new(
        "RGB",
        (FRAME_WIDTH, FRAME_HEIGHT),
        BLACK,
    )

    for step in range(steps, 0, -1):
        progress = step / steps

        radius = int(
            max_radius
            * (progress ** 1.35)
        )

        frame = Image.composite(
            current_scene,
            black_frame,
            create_iris_mask(radius),
        )

        draw_iris_blades(
            frame=frame,
            radius=max(radius, 20),
            opacity=150,
        )

        frames.append(frame)

    frames.extend(
        [
            black_frame.copy(),
            black_frame.copy(),
        ]
    )

    for step in range(1, steps + 1):
        progress = step / steps

        radius = int(
            max_radius
            * (progress ** 0.76)
        )

        frame = Image.composite(
            next_scene,
            black_frame,
            create_iris_mask(radius),
        )

        draw_iris_blades(
            frame=frame,
            radius=max(radius, 20),
            opacity=max(
                35,
                int(150 * (1 - progress)),
            ),
        )

        frames.append(frame)

    frames.append(next_scene.copy())

    return frames


# ============================================================
# TRANSITION 5 — CUMULATIVE PROJECTOR SWEEP
# ============================================================

def create_cumulative_projector_mask(
    reveal_boundary: int,
    feather_radius: int,
) -> Image.Image:
    """
    Create a cumulative reveal mask.

    Everything behind the moving beam remains permanently revealed,
    preventing the animation from returning to the previous scene.
    """

    mask = Image.new(
        "L",
        (FRAME_WIDTH, FRAME_HEIGHT),
        0,
    )

    draw = ImageDraw.Draw(mask)

    diagonal_offset = 230

    draw.polygon(
        [
            (0, 0),
            (
                reveal_boundary,
                0,
            ),
            (
                reveal_boundary + diagonal_offset,
                FRAME_HEIGHT,
            ),
            (0, FRAME_HEIGHT),
        ],
        fill=255,
    )

    return mask.filter(
        ImageFilter.GaussianBlur(
            radius=feather_radius
        )
    )


def draw_projector_beam(
    frame: Image.Image,
    beam_center_x: int,
    opacity_factor: float,
) -> None:
    """Draw the moving projector glow above the cumulative reveal."""

    overlay = Image.new(
        "RGBA",
        (FRAME_WIDTH, FRAME_HEIGHT),
        (0, 0, 0, 0),
    )

    draw = ImageDraw.Draw(overlay)

    beam_width = 350

    fill_alpha = clamp(
        int(58 * opacity_factor),
        0,
        255,
    )

    core_alpha = clamp(
        int(115 * opacity_factor),
        0,
        255,
    )

    draw.polygon(
        [
            (
                beam_center_x - 90,
                0,
            ),
            (
                beam_center_x + 90,
                0,
            ),
            (
                beam_center_x + beam_width,
                FRAME_HEIGHT,
            ),
            (
                beam_center_x - beam_width,
                FRAME_HEIGHT,
            ),
        ],
        fill=(*PROJECTOR_COLOR, fill_alpha),
    )

    draw.line(
        (
            beam_center_x,
            0,
            beam_center_x + 100,
            FRAME_HEIGHT,
        ),
        fill=(*WHITE, core_alpha),
        width=18,
    )

    overlay = overlay.filter(
        ImageFilter.GaussianBlur(radius=34)
    )

    frame.paste(
        overlay,
        (0, 0),
        overlay,
    )


def create_projector_sweep(
    current_scene: Image.Image,
    next_scene: Image.Image,
    reveal_steps: int = 30,
    exit_steps: int = 12,
    settle_steps: int = 5,
) -> list[Image.Image]:
    """
    Reveal the Box Office scene cumulatively.

    The previous scene can never return after the projector has passed.
    The beam continues beyond the screen, fades naturally, and settles
    on an unchanged copy of the next scene.
    """

    frames: list[Image.Image] = []

    dark_current = adjust_brightness(
        current_scene,
        0.58,
    )

    start_boundary = -300
    end_boundary = FRAME_WIDTH + 260

    for step in range(reveal_steps + 1):
        progress = step / reveal_steps

        eased_progress = progress ** 0.84

        reveal_boundary = int(
            start_boundary
            + (
                end_boundary - start_boundary
            )
            * eased_progress
        )

        mask = create_cumulative_projector_mask(
            reveal_boundary=reveal_boundary,
            feather_radius=54,
        )

        frame = Image.composite(
            next_scene,
            dark_current,
            mask,
        )

        beam_center_x = reveal_boundary - 35

        draw_projector_beam(
            frame=frame,
            beam_center_x=beam_center_x,
            opacity_factor=1.0,
        )

        frames.append(frame)

    # Act V is now completely revealed.
    # The beam continues to leave the screen without changing the scene.
    for exit_step in range(1, exit_steps + 1):
        progress = exit_step / exit_steps

        frame = next_scene.copy()

        beam_center_x = int(
            FRAME_WIDTH
            + 50
            + progress * 700
        )

        draw_projector_beam(
            frame=frame,
            beam_center_x=beam_center_x,
            opacity_factor=1.0 - progress,
        )

        frames.append(frame)

    # Exact Act V frames ensure no visual jump before the main scene hold.
    for _ in range(settle_steps):
        frames.append(
            next_scene.copy()
        )

    return frames


# ============================================================
# FINAL CURTAIN CLOSE
# ============================================================

def create_curtain_close(
    current_scene: Image.Image,
    steps: int = 24,
) -> list[Image.Image]:
    """Close the burgundy curtain over the final Box Office scene."""

    frames: list[Image.Image] = []

    closed_curtain = create_closed_curtain_base()

    for step in range(steps + 1):
        progress = step / steps

        eased_progress = 1 - (
            (1 - progress) ** 3
        )

        opening_progress = 1 - eased_progress

        frame = adjust_brightness(
            current_scene,
            1.0 - 0.38 * eased_progress,
        )

        for side in ("left", "right"):
            mask = create_curtain_panel_mask(
                side=side,
                opening_progress=opening_progress,
            )

            frame.paste(
                closed_curtain,
                (0, 0),
                mask,
            )

        frames.append(frame)

    frames.append(
        closed_curtain.copy()
    )

    return frames


# ============================================================
# CLOSING CURTAIN FINALE
# ============================================================

def draw_closing_message(
    frame: Image.Image,
    opacity: int,
) -> None:
    """Draw the final theatrical thank-you message."""

    overlay = Image.new(
        "RGBA",
        (FRAME_WIDTH, FRAME_HEIGHT),
        (0, 0, 0, 0),
    )

    draw = ImageDraw.Draw(overlay)

    production_font = get_font(
        18,
        bold=True,
    )

    title_font = get_font(
        42,
        bold=True,
        serif=True,
    )

    subtitle_font = get_font(
        20,
    )

    draw_centered_text(
        draw=draw,
        text="A CASTILLO ENGINEERING PRODUCTION",
        y_position=305,
        font=production_font,
        fill=(*GOLD_LIGHT, opacity),
        spacing=4,
    )

    draw.line(
        (345, 356, 515, 356),
        fill=(*GOLD, opacity),
        width=2,
    )

    draw.line(
        (685, 356, 855, 356),
        fill=(*GOLD, opacity),
        width=2,
    )

    draw.polygon(
        [
            (600, 347),
            (609, 356),
            (600, 365),
            (591, 356),
        ],
        fill=(*GOLD_LIGHT, opacity),
    )

    draw_centered_text(
        draw=draw,
        text="THANK YOU FOR ATTENDING",
        y_position=390,
        font=title_font,
        fill=(255, 248, 223, opacity),
        spacing=2,
    )

    draw_centered_text(
        draw=draw,
        text="THE FULL INTERACTIVE PRODUCTION IS COMING NEXT",
        y_position=458,
        font=subtitle_font,
        fill=(224, 225, 231, opacity),
        spacing=2,
    )

    frame.paste(
        overlay,
        (0, 0),
        overlay,
    )


def calculate_closing_message_opacity(
    progress: float,
) -> int:
    """Fade the closing message in, hold it, and fade it out."""

    if progress < 0.22:
        opacity = int(
            255 * (progress / 0.22)
        )
    elif progress < 0.72:
        opacity = 255
    else:
        opacity = int(
            255 * ((1.0 - progress) / 0.28)
        )

    return clamp(
        opacity,
        0,
        255,
    )


def create_closing_curtain_finale(
    current_scene: Image.Image,
    closing_steps: int = 24,
    message_steps: int = 32,
) -> tuple[list[Image.Image], list[int]]:
    """
    Close the curtains, restore the premiere searchlights,
    display the closing message, and prepare a smooth loop.
    """

    frames: list[Image.Image] = []
    durations: list[int] = []

    # First close the curtains over the Box Office scene.
    curtain_frames = create_curtain_close(
        current_scene=current_scene,
        steps=closing_steps,
    )

    for curtain_frame in curtain_frames:
        frames.append(curtain_frame)
        durations.append(
            TRANSITION_DURATION_MS
        )

    closed_curtain = create_closed_curtain_base()

    # Then show moving lights and the closing message.
    for step in range(message_steps):
        progress = step / max(
            message_steps - 1,
            1,
        )

        frame = closed_curtain.copy()

        # End near the same searchlight position used by
        # the beginning of the prologue for a smoother loop.
        light_progress = (
            0.70 + progress * 0.30
        ) % 1.0

        draw_searchlights(
            frame=frame,
            progress=light_progress,
            intensity=1.0,
        )

        draw_closing_message(
            frame=frame,
            opacity=calculate_closing_message_opacity(
                progress
            ),
        )

        frames.append(frame)
        durations.append(
            PROLOGUE_FRAME_DURATION_MS
        )

    # Final curtain frames contain lights but no text,
    # allowing the GIF to loop naturally into its prologue.
    for step in range(5):
        progress = step / 4

        frame = closed_curtain.copy()

        draw_searchlights(
            frame=frame,
            progress=progress * 0.04,
            intensity=1.0,
        )

        frames.append(frame)
        durations.append(
            PROLOGUE_FRAME_DURATION_MS
        )

    return frames, durations

# ============================================================
# SCENE LOADING
# ============================================================

def load_scenes() -> list[Image.Image]:
    """Convert and normalize all SVG slides."""

    normalized_scenes: list[Image.Image] = []

    print(
        "🎬 Preparing standardized 1200 × 860 scenes..."
    )

    for index, scene_filename in enumerate(
        SCENES,
        start=1,
    ):
        svg_path = (
            IMAGES_DIRECTORY
            / scene_filename
        )

        png_path = (
            FRAMES_DIRECTORY
            / f"scene-{index:02d}.png"
        )

        if not svg_path.exists():
            raise FileNotFoundError(
                f"Missing SVG scene: {svg_path}"
            )

        convert_svg_to_png(
            svg_path=svg_path,
            png_path=png_path,
        )

        with Image.open(png_path) as converted_image:
            normalized_scene = normalize_scene(
                converted_image
            )

        normalized_scene.save(
            png_path,
            format="PNG",
            optimize=True,
        )

        normalized_scenes.append(
            normalized_scene
        )

        print(
            f"✅ Scene {index}: "
            f"{scene_filename} — "
            f"{normalized_scene.width} × "
            f"{normalized_scene.height}"
        )

    return normalized_scenes


# ============================================================
# GIF EXPORT
# ============================================================

def save_trailer_gif(
    frames: list[Image.Image],
    durations: list[int],
) -> None:
    """Export all frames as an optimized looping GIF."""

    if not frames:
        raise ValueError(
            "No animation frames were generated."
        )

    if len(frames) != len(durations):
        raise ValueError(
            "Frame and duration counts do not match."
        )

    first_frame = frames[0]
    remaining_frames = frames[1:]

    first_frame.save(
        OUTPUT_GIF,
        save_all=True,
        append_images=remaining_frames,
        duration=durations,
        loop=0,
        optimize=True,
        disposal=2,
    )


# ============================================================
# TRAILER ASSEMBLY HELPERS
# ============================================================

def add_transition_frames(
    animation_frames: list[Image.Image],
    frame_durations: list[int],
    transition_frames: list[Image.Image],
) -> None:
    """Append transition frames with uniform timing."""

    animation_frames.extend(
        transition_frames
    )

    frame_durations.extend(
        [
            TRANSITION_DURATION_MS
        ]
        * len(transition_frames)
    )


def add_scene(
    animation_frames: list[Image.Image],
    frame_durations: list[int],
    scene: Image.Image,
) -> None:
    """Add one full scene."""

    animation_frames.append(
        scene
    )

    frame_durations.append(
        SCENE_DURATION_MS
    )


# ============================================================
# TRAILER GENERATION
# ============================================================

def build_trailer() -> None:
    """Assemble the complete cinematic GitHub trailer."""

    create_output_directories()

    scenes = load_scenes()

    animation_frames: list[Image.Image] = []
    frame_durations: list[int] = []

    print(
        "🎭 Building closed-curtain premiere..."
    )

    prologue_frames, prologue_durations = (
        create_curtain_prologue()
    )

    animation_frames.extend(
        prologue_frames
    )

    frame_durations.extend(
        prologue_durations
    )

    print(
        "🎟️ Opening the theater curtains..."
    )

    add_transition_frames(
        animation_frames,
        frame_durations,
        create_outward_curtain_opening(
            scenes[0]
        ),
    )

    add_scene(
        animation_frames,
        frame_durations,
        scenes[0],
    )

    print(
        "🎞️ Opening Credits → Feature Presentation: "
        "film-strip wipe"
    )

    add_transition_frames(
        animation_frames,
        frame_durations,
        create_film_reel_wipe(
            scenes[0],
            scenes[1],
        ),
    )

    add_scene(
        animation_frames,
        frame_durations,
        scenes[1],
    )

    print(
        "🎥 Feature Presentation → Production Architecture: "
        "horizontal cinema shutter"
    )

    add_transition_frames(
        animation_frames,
        frame_durations,
        create_horizontal_shutter_transition(
            scenes[1],
            scenes[2],
        ),
    )

    add_scene(
        animation_frames,
        frame_durations,
        scenes[2],
    )

    print(
        "🎞️ Production Architecture → Technical Repertoire: "
        "cinematic optical dissolve"
    )

    add_transition_frames(
        animation_frames,
        frame_durations,
        create_optical_dissolve_transition(
            scenes[2],
            scenes[3],
        ),
    )

    add_scene(
        animation_frames,
        frame_durations,
        scenes[3],
    )

    print(
        "📷 Technical Repertoire → Selected Productions: "
        "mechanical iris"
    )

    add_transition_frames(
        animation_frames,
        frame_durations,
        create_iris_transition(
            scenes[3],
            scenes[4],
        ),
    )

    add_scene(
        animation_frames,
        frame_durations,
        scenes[4],
    )

    print(
        "📽️ Selected Productions → Box Office: "
        "corrected cumulative projector sweep"
    )

    add_transition_frames(
        animation_frames,
        frame_durations,
        create_projector_sweep(
            scenes[4],
            scenes[5],
        ),
    )

    add_scene(
        animation_frames,
        frame_durations,
        scenes[5],
    )

    print(
        "🎭 Closing the curtains and presenting "
        "the theatrical finale..."
    )

    closing_frames, closing_durations = (
        create_closing_curtain_finale(
            current_scene=scenes[5]
        )
    )

    animation_frames.extend(
        closing_frames
    )

    frame_durations.extend(
        closing_durations
    )

    save_trailer_gif(
        frames=animation_frames,
        durations=frame_durations,
    )

    print()
    print(
        "🎟️ Cinematic GitHub trailer "
        "created successfully!"
    )
    print(
        f"📍 Output: {OUTPUT_GIF}"
    )
    print(
        f"🎞️ Scenes: {len(scenes)}"
    )
    print(
        f"🖼️ Animation frames: "
        f"{len(animation_frames)}"
    )


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":
    try:
        build_trailer()

    except FileNotFoundError as error:
        print(f"❌ {error}")

    except Exception as error:
        print(
            "❌ Trailer generation failed: "
            f"{error}"
        )
        raise