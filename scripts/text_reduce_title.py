import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter


def absolute_perfection_gradient_text(input_image_path, output_image_path):
    print("Step 1: Loading original text image...")
    img = cv2.imread(input_image_path)
    if img is None:
        print(f"Error: Could not open image at {input_image_path}")
        return

    h, w, c = img.shape

    # --- FIX 1: PIXEL-PERFECT LETTER ISOLATION ---
    surgical_mask = np.zeros((h, w), dtype=np.uint8)
    text_zone_top = int(h * 0.42)
    text_zone_bottom = int(h * 0.54)

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lower_gold = np.array([10, 40, 90])
    upper_gold = np.array([30, 255, 255])
    gold_mask = cv2.inRange(hsv, lower_gold, upper_gold)

    surgical_mask[text_zone_top:text_zone_bottom, :] = gold_mask[text_zone_top:text_zone_bottom, :]

    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    surgical_mask = cv2.dilate(surgical_mask, kernel, iterations=1)

    print("Step 2: Surgically vanishing the old text...")
    clean_img = cv2.inpaint(img, surgical_mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)

    # --- FIX 2: RENDER SHARP HOLLYWOOD MARQUEE GRADIENT BOLD TEXT ---
    print("Step 3: Rendering advanced cinematic typography effects...")

    text_to_print = "THANK YOU FOR ATTENDING"
    font_size = 76
    font_path = "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"

    try:
        font = ImageFont.truetype(font_path, font_size)
    except IOError:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Times.ttc", font_size, index=1)

    # Compute bounding geometry
    temp_canvas = Image.new("L", (w, h), 0)
    temp_draw = ImageDraw.Draw(temp_canvas)
    bbox = temp_draw.textbbox((0, 0), text_to_print, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    x_pos = (w - text_width) // 2
    y_pos = int(h * 0.435)

    pil_background = Image.fromarray(cv2.cvtColor(clean_img, cv2.COLOR_BGR2RGB))

    # ADJUSTMENT 3: Micro-Feather Outer Glow (Only 5% to gently soften edges without blur)
    # A tight radius of 2 pixels creates a premium edge-bleed instead of a muddy cloud
    glow_mask = Image.new("L", (w, h), 0)
    glow_draw = ImageDraw.Draw(glow_mask)
    glow_draw.text((x_pos, y_pos), text_to_print, font=font, fill=130)  # Lower opacity for 5% presence
    glow_mask_blurred = glow_mask.filter(ImageFilter.GaussianBlur(radius=2))
    glow_color_img = Image.new("RGB", (w, h), (245, 195, 90))
    pil_background.paste(glow_color_img, (0, 0), mask=glow_mask_blurred)

    # LAYER A: Create the High-Contrast 3D Bevel, Emboss, and Depth Mask
    text_shape_mask = Image.new("L", (w, h), 0)
    mask_draw = ImageDraw.Draw(text_shape_mask)

    # 1. Base dark background ambient drop shadow for anchoring
    shadow_color = 30
    for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)]:
        mask_draw.text((x_pos + dx, y_pos + dy), text_to_print, font=font, fill=shadow_color)

    # ADJUSTMENT 2: Increased Bevel Contrast
    # Shifting bottom shadow undercut to pure black (0) for maximum chiseled look
    mask_draw.text((x_pos + 2, y_pos + 2), text_to_print, font=font, fill=0)

    # Shifting top metallic lip highlight to maximum brightness (255) for crisp reflections
    mask_draw.text((x_pos - 1, y_pos - 1), text_to_print, font=font, fill=255)

    # 4. Foreground text envelope block stamp
    mask_draw.text((x_pos, y_pos), text_to_print, font=font, fill=255)

    # LAYER B: Build the Multi-Stop Metallic Gradient Canvas with Enhanced Specular Highlights
    gradient_image = Image.new("RGB", (w, h))
    gradient_draw = ImageDraw.Draw(gradient_image)

    # Color Stop Configurations (R, G, B channels)
    stop_champagne = np.array([255, 235, 150])  # Bright reflective top color
    stop_rich_gold = np.array([210, 160, 55])  # Solid metallic center body color
    stop_antique_gold = np.array([140, 95, 25])  # Rich brassy shadows base color

    gradient_box_height = text_height + 15
    for y_coord in range(y_pos, y_pos + gradient_box_height):
        if y_coord >= h: break

        # Calculate normal relative height position factor (0.0 at top to 1.0 at bottom)
        t = (y_coord - y_pos) / float(gradient_box_height)
        t = max(0.0, min(1.0, t))

        # 1. Draw multi-stop blend interpolation
        if t < 0.5:
            factor = t / 0.5
            current_color = (1.0 - factor) * stop_champagne + factor * stop_rich_gold
        else:
            factor = (t - 0.5) / 0.5
            current_color = (1.0 - factor) * stop_rich_gold + factor * stop_antique_gold

        # ADJUSTMENT 1: Enhanced Metallic Reflection (Specular Highlight)
        # Shifted blend ratio from 0.45 to 0.58 for a sharper, shinier polished brass reflection
        if 0.18 <= t <= 0.32:
            glare_center = 0.25
            glare_intensity = 1.0 - (abs(t - glare_center) / 0.07)
            specular_white = np.array([255, 250, 225])
            current_color = (1.0 - glare_intensity * 0.58) * current_color + (glare_intensity * 0.58) * specular_white

        gradient_draw.line([(0, y_coord), (w, y_coord)], fill=tuple(current_color.astype(int)))

    # LAYER C: Merge metallic text layer straight onto the clean backdrop
    pil_background.paste(gradient_image, (0, 0), mask=text_shape_mask)

    # Convert back to OpenCV format and export file
    final_output = cv2.cvtColor(np.array(pil_background), cv2.COLOR_RGB2BGR)
    cv2.imwrite(output_image_path, final_output)
    print(f"🎉 Success! Crisply defined bold gradient layout saved to: {output_image_path}")


# --- RUN THE SCRIPT ---
input_file = '/Users/vincent/Documents/PyCharmProjects/vcast525/assets/trailer/closing-theater-curtain.png'
output_file = '/Users/vincent/Documents/PyCharmProjects/vcast525/assets/trailer/closing-curtain-perfect-text.png'

absolute_perfection_gradient_text(input_file, output_file)

