import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

os.makedirs('ppt_assets', exist_ok=True)

def create_tech_background(filename, width=1920, height=1080, is_title=False):
    # Create base gradient image
    img = Image.new('RGB', (width, height), '#030712')
    draw = ImageDraw.Draw(img)

    # Vertical gradient: dark navy (#030712) to royal blue (#0c236e) to deep navy (#050d2c)
    for y in range(height):
        # Ratio
        ratio = y / height
        if is_title:
            # Radial / angled glow towards center-right
            r = int(3 + 12 * (1 - abs(ratio - 0.45) * 1.5))
            g = int(7 + 35 * (1 - abs(ratio - 0.45) * 1.5))
            b = int(18 + 115 * (1 - abs(ratio - 0.45) * 1.5))
        else:
            # Subtler gradient for content slides
            r = int(3 + 8 * (1 - abs(ratio - 0.5)))
            g = int(7 + 25 * (1 - abs(ratio - 0.5)))
            b = int(18 + 75 * (1 - abs(ratio - 0.5)))
        r = max(2, min(255, r))
        g = max(5, min(255, g))
        b = max(15, min(255, b))
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Add subtle blue radial glow on the right
    glow_center_x = int(width * 0.75) if is_title else int(width * 0.85)
    glow_center_y = int(height * 0.45) if is_title else int(height * 0.4)
    glow_radius = int(width * 0.4) if is_title else int(width * 0.3)
    
    # Draw tech grid / circuit lines
    cyan = (0, 229, 255)
    cyan_faint = (0, 180, 230, 80)
    cyan_glow = (0, 240, 255)

    if is_title:
        # Top circuit horizontal line
        draw.line([(width * 0.05, height * 0.22), (width * 0.18, height * 0.22)], fill=cyan, width=3)
        draw.line([(width * 0.18, height * 0.22), (width * 0.24, height * 0.26)], fill=cyan, width=3)
        draw.line([(width * 0.24, height * 0.26), (width * 0.65, height * 0.26)], fill=cyan, width=3)
        draw.rectangle([(width * 0.45, height * 0.25), (width * 0.52, height * 0.27)], fill=cyan)

        # Left circuit vertical line
        draw.line([(width * 0.05, height * 0.22), (width * 0.05, height * 0.78)], fill=cyan, width=3)
        draw.rectangle([(width * 0.045, height * 0.50), (width * 0.055, height * 0.53)], fill=cyan)
        draw.line([(width * 0.05, height * 0.78), (width * 0.15, height * 0.86)], fill=cyan, width=3)
        draw.line([(width * 0.15, height * 0.86), (width * 0.68, height * 0.86)], fill=cyan, width=3)
        draw.line([(width * 0.68, height * 0.86), (width * 0.74, height * 0.78)], fill=cyan, width=3)
        draw.line([(width * 0.74, height * 0.78), (width * 0.82, height * 0.78)], fill=cyan, width=3)

        # Right HUD corner bracket [ ]
        bx, by, bw, bh = int(width * 0.82), int(height * 0.28), int(width * 0.12), int(height * 0.48)
        # Top-left corner
        draw.line([(bx, by), (bx + 40, by)], fill=cyan, width=12)
        draw.line([(bx, by), (bx, by + 40)], fill=cyan, width=12)
        # Top-right corner
        draw.line([(bx + bw - 40, by), (bx + bw, by)], fill=cyan, width=4)
        draw.line([(bx + bw, by), (bx + bw, by + 40)], fill=cyan, width=4)
        # Bottom-left corner
        draw.line([(bx, by + bh), (bx + 40, by + bh)], fill=cyan, width=12)
        draw.line([(bx, by + bh - 40), (bx, by + bh)], fill=cyan, width=12)
        # Bottom-right corner
        draw.line([(bx + bw - 40, by + bh), (bx + bw, by + bh)], fill=cyan, width=4)
        draw.line([(bx + bw, by + bh - 40), (bx + bw, by + bh)], fill=cyan, width=4)
        # Connect vertical line on right side of bracket
        draw.line([(bx + 8, by + 40), (bx + 8, by + bh - 40)], fill=cyan, width=3)

        # Halftone dot matrix on far right
        for dx in range(bx + 30, width - 40, 24):
            for dy in range(int(height * 0.5), int(height * 0.9), 24):
                draw.ellipse([(dx, dy), (dx + 3, dy + 3)], fill=(0, 160, 220))

        # Bottom ventilation / sloped bar
        vx, vy = int(width * 0.42), int(height * 0.78)
        draw.rectangle([(vx, vy), (vx + 220, vy + 12)], fill=cyan)
        for i in range(7):
            sx = vx + i * 32
            draw.polygon([(sx + 16, vy + 24), (sx + 40, vy + 24), (sx + 24, vy + 48), (sx, vy + 48)], fill=cyan)

        # Bottom-left tech chevrons
        cx, cy = int(width * 0.12), int(height * 0.76)
        for c in range(3):
            ox = cx + c * 52
            # draw hexagonal chevron
            draw.polygon([
                (ox, cy), (ox + 20, cy - 20), (ox + 34, cy - 20),
                (ox + 20, cy), (ox + 34, cy + 20), (ox + 20, cy + 20)
            ], outline=cyan, width=3)
            draw.polygon([
                (ox - 8, cy), (ox + 12, cy - 20), (ox + 26, cy - 20),
                (ox + 12, cy), (ox + 26, cy + 20), (ox + 12, cy + 20)
            ], outline=cyan, width=2)
    else:
        # Subtle top tech accent line
        draw.line([(width * 0.04, 35), (width * 0.96, 35)], fill=(0, 180, 220), width=1)
        draw.rectangle([(width * 0.04, 33), (width * 0.12, 37)], fill=cyan)
        # Subtle bottom tech accent line
        draw.line([(width * 0.04, height - 35), (width * 0.96, height - 35)], fill=(0, 140, 200), width=1)
        draw.rectangle([(width * 0.88, height - 37), (width * 0.96, height - 33)], fill=cyan)

    img.save(filename, quality=95)
    print(f'Saved background: {filename}')

create_tech_background('ppt_assets/bg_title.png', is_title=True)
create_tech_background('ppt_assets/bg_content.png', is_title=False)

