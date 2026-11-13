#!/usr/bin/env python3
"""
Renders whiteboard.excalidraw directly to case_details/whiteboard.png using PIL.
Zero external browser dependencies, runs in sandbox, 100% reliable.
"""

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def render_excalidraw(
    input_path: str = "whiteboard.excalidraw",
    output_path: str = "case_details/whiteboard.png",
):
    in_file = Path(input_path)
    if not in_file.exists():
        print(f"Error: {input_path} not found.", file=sys.stderr)
        sys.exit(1)

    with open(in_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    elements = [e for e in data.get("elements", []) if not e.get("isDeleted", False)]
    if not elements:
        print("Warning: No active elements found in Excalidraw file.", file=sys.stderr)
        return

    # Calculate canvas bounds
    min_x = min(e["x"] for e in elements)
    min_y = min(e["y"] for e in elements)
    max_x = max(e["x"] + e.get("width", 0) for e in elements)
    max_y = max(e["y"] + e.get("height", 0) for e in elements)

    pad = 50
    origin_x = min_x - pad
    origin_y = min_y - pad
    width = int(max_x - min_x + pad * 2)
    height = int(max_y - min_y + pad * 2)

    bg_color = data.get("appState", {}).get("viewBackgroundColor", "#ffffff")
    img = Image.new("RGBA", (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    # Load system or default font
    try:
        font_large = ImageFont.truetype(
            "/System/Library/Fonts/Helvetica.ttc", 22, index=1
        )
        font_title = ImageFont.truetype(
            "/System/Library/Fonts/Helvetica.ttc", 17, index=1
        )
        font_mid = ImageFont.truetype(
            "/System/Library/Fonts/Helvetica.ttc", 13, index=0
        )
        ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 13, index=1)
        font_small = ImageFont.truetype(
            "/System/Library/Fonts/Helvetica.ttc", 11, index=0
        )
        ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 11, index=1)
        font_emoji = ImageFont.truetype(
            "/System/Library/Fonts/Apple Color Emoji.ttc", 32
        )
        font_emoji_20 = ImageFont.truetype(
            "/System/Library/Fonts/Apple Color Emoji.ttc", 20
        )
    except (OSError, KeyError):
        font_large = ImageFont.load_default()
        font_title = font_large
        font_mid = font_large
        font_small = font_large
        font_emoji = None
        font_emoji_20 = None

    # In Excalidraw, render order matches array order so badges overlay lines cleanly
    for el in elements:
        t_type = el.get("type")

        # 1. Shapes
        if t_type in ("rectangle", "diamond", "ellipse"):
            rx = int(el["x"] - origin_x)
            ry = int(el["y"] - origin_y)
            rw = int(el.get("width", 10))
            rh = int(el.get("height", 10))
            stroke = el.get("strokeColor", "#1e293b")
            bg = el.get("backgroundColor", "transparent")
            stroke_w = int(max(1, el.get("strokeWidth", 1)))
            fill_arg = None if bg == "transparent" else bg

            if t_type == "ellipse":
                draw.ellipse(
                    [rx, ry, rx + rw, ry + rh],
                    fill=fill_arg,
                    outline=stroke,
                    width=stroke_w,
                )
            else:
                draw.rounded_rectangle(
                    [rx, ry, rx + rw, ry + rh],
                    radius=8,
                    fill=fill_arg,
                    outline=stroke,
                    width=stroke_w,
                )

        # 2. Arrows & Lines
        elif t_type in ("line", "arrow"):
            lx = el["x"] - origin_x
            ly = el["y"] - origin_y
            stroke = el.get("strokeColor", "#0284c7")
            stroke_w = int(max(1, el.get("strokeWidth", 2)))
            points = el.get("points", [[0, 0], [10, 0]])

            abs_points = [(lx + p[0], ly + p[1]) for p in points]
            for i in range(len(abs_points) - 1):
                p1 = abs_points[i]
                p2 = abs_points[i + 1]
                draw.line([p1, p2], fill=stroke, width=stroke_w)

            # Draw arrowhead if arrow
            if t_type == "arrow" and len(abs_points) >= 2:
                p_prev = abs_points[-2]
                p_end = abs_points[-1]
                dx = p_end[0] - p_prev[0]
                dy = p_end[1] - p_prev[1]
                angle = math.atan2(dy, dx)
                arrow_len = 13
                arrow_angle = math.pi / 6

                left_x = p_end[0] - arrow_len * math.cos(angle - arrow_angle)
                left_y = p_end[1] - arrow_len * math.sin(angle - arrow_angle)
                right_x = p_end[0] - arrow_len * math.cos(angle + arrow_angle)
                right_y = p_end[1] - arrow_len * math.sin(angle + arrow_angle)

                draw.polygon([p_end, (left_x, left_y), (right_x, right_y)], fill=stroke)

        # 3. Texts
        elif t_type == "text":
            tx = int(el["x"] - origin_x)
            ty = int(el["y"] - origin_y)
            text_content = el.get("text", "")
            stroke = el.get("strokeColor", "#0f172a")
            size = el.get("fontSize", 14)
            align = el.get("textAlign", "left")

            # Check if text is a standalone emoji (exclude punctuation like • 0x2022 and — 0x2014)
            is_emoji = el.get("id", "").startswith("ic_") or (
                len(text_content.strip()) <= 2
                and any(ord(c) >= 0x1F000 for c in text_content)
            )
            if is_emoji and font_emoji:
                efont = font_emoji if size >= 24 else font_emoji_20
                if el.get("width") and el.get("height"):
                    bbox = draw.textbbox((0, 0), text_content, font=efont)
                    tw = bbox[2] - bbox[0]
                    th = bbox[3] - bbox[1]
                    draw.text(
                        (tx + (el["width"] - tw) / 2, ty + (el["height"] - th) / 2 - 2),
                        text_content,
                        font=efont,
                        embedded_color=True,
                    )
                else:
                    draw.text((tx, ty), text_content, font=efont, embedded_color=True)
                continue

            if size >= 22:
                font = font_large
            elif size >= 16:
                font = font_title
            elif size >= 13:
                font = font_mid
            else:
                font = font_small

            # Centering calculation if align == "center" and element has defined width
            if align == "center" and el.get("width"):
                bbox = draw.multiline_textbbox(
                    (0, 0), text_content, font=font, spacing=3, align="center"
                )
                text_w = bbox[2] - bbox[0]
                box_center_x = tx + el.get("width") / 2
                draw_x = box_center_x - text_w / 2
                draw.multiline_text(
                    (draw_x, ty),
                    text_content,
                    fill=stroke,
                    font=font,
                    spacing=3,
                    align="center",
                )
            else:
                draw.multiline_text(
                    (tx, ty),
                    text_content,
                    fill=stroke,
                    font=font,
                    spacing=3,
                    align="left",
                )

    # Convert to RGB and save
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    rgb_img = img.convert("RGB")
    rgb_img.save(str(out_file), "PNG", quality=95)
    print(f"Rendered {len(elements)} elements to {out_file} ({width}x{height} px)")


if __name__ == "__main__":
    render_excalidraw()
