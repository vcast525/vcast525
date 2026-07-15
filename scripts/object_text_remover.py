import cv2
import numpy as np


def smooth_vertical_interpolation(image_path, output_path):
    print("Loading original image...")
    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Could not open image at {image_path}")
        return

    h, w, c = img.shape

    # 1. Create a clean mask of the areas to fix
    mask = np.zeros((h, w), dtype=np.uint8)

    # Precise vertical boundaries for each text line
    # Band 1: Top divider line & diamond
    mask[int(h * 0.31):int(h * 0.39), int(w * 0.22):int(w * 0.78)] = 255

    # NEW FEATURE: Target the remaining center diamond piece precisely
    # It lives between 48% and 52% width, stretching down to 53% height
    mask[int(h * 0.31):int(h * 0.53), int(w * 0.48):int(w * 0.52)] = 255

    # Band 2: "THANK YOU FOR ATTENDING"
    mask[int(h * 0.41):int(h * 0.54), int(w * 0.12):int(w * 0.92)] = 255

    # Band 3: Middle filigree accent line
    mask[int(h * 0.55):int(h * 0.61), int(w * 0.30):int(w * 0.70)] = 255

    # Band 4: "THE FULL INTERACTIVE PRODUCTION..."
    mask[int(h * 0.62):int(h * 0.68), int(w * 0.18):int(w * 0.82)] = 255

    # Band 5: Bottom stars
    mask[int(h * 0.69):int(h * 0.75), int(w * 0.40):int(w * 0.60)] = 255

    # 2. Execute custom column-by-column vertical repair
    print("Repairing pleats column-by-column...")
    result = img.copy()

    for x in range(w):
        y = 0
        while y < h:
            # If we find a pixel marked for removal
            if mask[y, x] == 255:
                y_start = y
                # Find where this specific masked block ends down the column
                while y < h and mask[y, x] == 255:
                    y += 1
                y_end = y - 1

                # Get the boundary colors directly above and below the text block
                top_pixel_idx = max(0, y_start - 2)
                bottom_pixel_idx = min(h - 1, y_end + 2)

                color_top = img[top_pixel_idx, x].astype(np.float32)
                color_bottom = img[bottom_pixel_idx, x].astype(np.float32)

                # Linearly fill the gap vertically
                gap_len = bottom_pixel_idx - top_pixel_idx
                if gap_len > 0:
                    for i, step_y in enumerate(range(top_pixel_idx + 1, bottom_pixel_idx)):
                        weight = i / float(gap_len)
                        # Blend the top color into the bottom color smoothly
                        blended_color = (1.0 - weight) * color_top + weight * color_bottom
                        result[step_y, x] = blended_color.astype(np.uint8)
            else:
                y += 1

    # 3. Save the crisp, smooth result
    cv2.imwrite(output_path, result)
    print(f"🎉 Success! Perfectly smooth curtains saved to: {output_path}")


# --- RUN THE SCRIPT ---
# Ensure this continues to pull your ORIGINAL text image so it repairs cleanly!
input_file = '/Users/vincent/Documents/PyCharmProjects/vcast525/assets/trailer/closing-theater-curtain.png'
output_file = '/Users/vincent/Documents/PyCharmProjects/vcast525/assets/trailer/clean-theater-curtain.png'

smooth_vertical_interpolation(input_file, output_file)
