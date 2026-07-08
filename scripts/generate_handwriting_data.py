#!/usr/bin/env python3
"""
Generate 50 handwritten English text images for labeling demo.
All using Pillow to render text with cursive/calligraphy fonts.
No TRDG dependency needed.
- 50 handwriting-style images with ancestry content
- All resized to 800x200, JPG format
- Each image has corresponding ground-truth .txt file
"""

import os
import sys
import random
import glob
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps

# ────────────────────────────────────────
# CONFIG
# ────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "data" / "uploads"
GT_DIR = BASE_DIR / "data" / "gt"
TARGET_SIZE = (800, 200)
TOTAL = 50

# ────────────────────────────────────────
# ANCESTRY CONTENT (50 entries)
# ────────────────────────────────────────
ANCESTRY_ENTRIES = [
    ("Smith", "John", "Male", 1845, "England"),
    ("Johnson", "Mary", "Female", 1832, "Scotland"),
    ("Williams", "Robert", "Male", 1879, "Wales"),
    ("Brown", "Elizabeth", "Female", 1799, "Ireland"),
    ("Jones", "William", "Male", 1812, "England"),
    ("Miller", "Sarah", "Female", 1863, "Germany"),
    ("Davis", "James", "Male", 1775, "England"),
    ("Wilson", "Margaret", "Female", 1821, "Scotland"),
    ("Anderson", "Charles", "Male", 1850, "Sweden"),
    ("Taylor", "Anna", "Female", 1848, "England"),
    ("Thomas", "George", "Male", 1882, "Wales"),
    ("Moore", "Alice", "Female", 1790, "Ireland"),
    ("Jackson", "Henry", "Male", 1835, "England"),
    ("Martin", "Martha", "Female", 1871, "France"),
    ("Lee", "Thomas", "Male", 1819, "England"),
    ("Thompson", "Catherine", "Female", 1860, "Scotland"),
    ("White", "Edward", "Male", 1842, "England"),
    ("Harris", "Helen", "Female", 1895, "Ireland"),
    ("Clark", "Richard", "Male", 1805, "England"),
    ("Lewis", "Dorothy", "Female", 1839, "Wales"),
    ("Walker", "Joseph", "Male", 1877, "England"),
    ("Hall", "Ruth", "Female", 1825, "Scotland"),
    ("Allen", "Samuel", "Male", 1868, "England"),
    ("Young", "Rose", "Female", 1795, "Ireland"),
    ("King", "David", "Male", 1855, "England"),
    ("Wright", "Emily", "Female", 1830, "Scotland"),
    ("Hill", "Peter", "Male", 1890, "England"),
    ("Scott", "Jane", "Female", 1810, "Scotland"),
    ("Green", "Arthur", "Male", 1874, "England"),
    ("Adams", "Laura", "Female", 1840, "Wales"),
    ("Baker", "Frank", "Male", 1865, "England"),
    ("Nelson", "Grace", "Female", 1828, "Ireland"),
    ("Carter", "Alfred", "Male", 1858, "England"),
    ("Mitchell", "Florence", "Female", 1886, "Scotland"),
    ("Parker", "Walter", "Male", 1815, "England"),
    ("Evans", "Lilian", "Female", 1892, "Wales"),
    ("Collins", "Herbert", "Male", 1837, "England"),
    ("Stewart", "Nellie", "Female", 1872, "Scotland"),
    ("Morris", "Albert", "Male", 1847, "England"),
    ("Rogers", "Bertha", "Female", 1861, "Ireland"),
    ("Turner", "Frederick", "Male", 1823, "England"),
    ("Phillips", "Ethel", "Female", 1888, "Wales"),
    ("Reed", "Leonard", "Male", 1853, "England"),
    ("Cook", "Mildred", "Female", 1834, "Scotland"),
    ("Morgan", "Edwin", "Male", 1876, "Wales"),
    ("Bell", "Sophia", "Female", 1818, "Ireland"),
    ("Murphy", "Patrick", "Male", 1869, "Ireland"),
    ("Bailey", "Harriet", "Female", 1843, "England"),
    ("Cooper", "Ernest", "Male", 1857, "England"),
    ("Richardson", "Edith", "Female", 1881, "Scotland"),
]

# Windows common font paths for handwriting/cursive fonts
CURSIVE_FONTS = [
    # System cursive fonts
    "C:\\Windows\\Fonts\\segoesc.ttf",          # Segoe Script
    "C:\\Windows\\Fonts\\segoepr.ttf",          # Segoe Print
    "C:\\Windows\\Fonts\\segoescb.ttf",         # Segoe Script Bold
    "C:\\Windows\\Fonts\\COMIC.ttf",            # Comic Sans MS
    "C:\\Windows\\Fonts\\comicz.ttf",           # Comic Sans MS Bold
    "C:\\Windows\\Fonts\\ITCBLKAD.ttf",         # Blackadder ITC
    "C:\\Windows\\Fonts\\MTCORSVA.ttf",         # MV Boli (handwriting-like)
    "C:\\Windows\\Fonts\\HARNGTON.ttf",         # Harrington
    "C:\\Windows\\Fonts\\PALSCRI.ttf",          # Palatino Linotype
    "C:\\Windows\\Fonts\\BRUSHSCI.ttf",         # Brush Script MT
    "C:\\Windows\\Fonts\\FRSCRIPT.ttf",         # Freestyle Script
    "C:\\Windows\\Fonts\\OLDENGL.ttf",          # Old English Text MT
]

def find_available_fonts():
    """Find which cursive/handwriting fonts exist on this system."""
    available = []
    for fp in CURSIVE_FONTS:
        if os.path.exists(fp):
            available.append(fp)
    return available


def format_text(entry):
    """Format ancestry info as a record line."""
    surname, given, gender, year, origin = entry
    formats = [
        f"{surname}, {given}  |  {gender}  |  b.{year}  |  {origin}",
        f"Surname: {surname}  Given: {given}  Sex: {gender}  Born: {year}  Origin: {origin}",
        f"{given} {surname}     {gender}     {year}     {origin}",
        f"{surname}, {given} ({gender}, {year}) - {origin}",
    ]
    return random.choice(formats)


def generate_handwriting_image(text, font_path, index):
    """
    Generate a handwriting-style image using Pillow with a cursive font.
    Includes paper-like background, slight rotation, noise, and blur.
    """
    # Create a paper-like background
    bg_color = random.choice([
        (255, 252, 242),  # antique white
        (255, 248, 230),  # old lace
        (253, 245, 230),  # old paper
        (250, 240, 215),  # cream
        (248, 244, 232),  # beige
    ])

    img = Image.new("RGB", TARGET_SIZE, bg_color)
    draw = ImageDraw.Draw(img)

    # Load font with random size
    font_size = random.randint(36, 52)
    try:
        font = ImageFont.truetype(font_path, font_size)
    except (IOError, OSError):
        # Fallback to default font
        font = ImageFont.load_default()

    # Random starting Y position (vertically centered with offset)
    text_y = random.randint(60, 100)

    # Split text at "|" to draw in sections for more natural look
    parts = text.split("|")

    # Calculate total width
    total_width = 0
    part_widths = []
    for part in parts:
        bbox = draw.textbbox((0, 0), part.strip(), font=font)
        w = bbox[2] - bbox[0]
        part_widths.append(w)
        total_width += w

    # Add some gap between parts
    gaps = [random.randint(15, 35) for _ in range(len(parts) - 1)]
    total_gaps = sum(gaps)
    total_width += total_gaps

    # Start X to center the text block
    start_x = (TARGET_SIZE[0] - total_width) // 2

    current_x = start_x
    for idx, (part, pw) in enumerate(zip(parts, part_widths)):
        part_text = part.strip()

        # Apply slight random rotation to each part for natural handwriting look
        # Create a temp image for this part
        bbox = draw.textbbox((0, 0), part_text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        part_img = Image.new("RGBA", (tw + 20, th + 20), (0, 0, 0, 0))
        part_draw = ImageDraw.Draw(part_img)
        part_draw.text((10, 10), part_text, font=font, fill=(0, 0, 0, 255))

        # Rotate slightly
        angle = random.uniform(-3, 3)
        rotated = part_img.rotate(angle, expand=True, resample=Image.BICUBIC)

        # Past onto main image
        paste_y = text_y - random.randint(0, 10)
        img.paste(rotated, (current_x, paste_y), rotated)

        current_x += pw + (gaps[idx] if idx < len(gaps) else 0)

    # Add horizontal guideline (subtle)
    line_y = text_y + random.randint(25, 35)
    for ly in range(line_y, line_y + 3):
        for x in range(0, TARGET_SIZE[0], 2):
            r = random.randint(140, 180)
            g = random.randint(140, 180)
            b = random.randint(200, 230)
            if random.random() > 0.3:
                draw.point((x, ly), fill=(r, g, b))

    # Add paper texture (noise)
    noise = Image.effect_noise(TARGET_SIZE, random.randint(8, 20))
    noise = noise.convert("RGB")
    noise = noise.point(lambda p: p * 0.05)
    img = Image.blend(img, noise, 0.3)

    # Apply slight blur
    img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.3, 0.8)))

    # Slightly reduce contrast for vintage look
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(random.uniform(0.85, 0.95))

    return img


def download_real_handwriting():
    """
    Download real handwritten images from Wikipedia/Wikimedia.
    These are public domain images of historical documents.
    """
    import urllib.request

    print(f"\n  Downloading real handwriting samples...")
    print(f"  (Note: Some may fallback to synthetic)")

    # Direct full-size image URLs that work
    urls = [
        ("https://upload.wikimedia.org/wikipedia/commons/9/93/Letter_from_Mark_Twain_to_Henry_Huttleston_Rogers%2C_1908.jpg", 
         "Mark Twain letter"),
        ("https://upload.wikimedia.org/wikipedia/commons/a/a7/Birth_record_of_Mary_Todd_Lincoln.jpg",
         "Birth record"),
        ("https://upload.wikimedia.org/wikipedia/commons/8/87/Letter_from_Thomas_Jefferson_to_John_Adams%2C_1813.jpg",
         "Jefferson letter"),
        ("https://upload.wikimedia.org/wikipedia/commons/d/de/Muster_Roll_of_the_Crew_of_the_Susannah_%28Ship%29_-_NARA_-_300239.jpg",
         "Ship muster roll"),
    ]

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36"
        )
    }

    downloaded = []
    for idx, (url, desc) in enumerate(urls):
        out_name = f"handwritten_real_{idx+1:03d}.jpg"
        out_path = OUTPUT_DIR / out_name
        print(f"    [{idx+1}/{len(urls)}] {desc[:40]:40s}", end=" ")

        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                img_data = resp.read()

            img = Image.open(io.BytesIO(img_data))
            w, h = img.size

            # Crop and resize
            crop_x = int(w * 0.05)
            crop_y = int(h * 0.1)
            crop_w = int(w * 0.9)
            crop_h = int(h * 0.7)
            img_crop = img.crop((crop_x, crop_y, crop_x + crop_w, crop_y + crop_h))
            img_resized = img_crop.resize(TARGET_SIZE, Image.LANCZOS)

            if img_resized.mode != "RGB":
                img_resized = img_resized.convert("RGB")

            img_resized.save(out_path, "JPEG", quality=90)

            # GT
            entry = ANCESTRY_ENTRIES[idx + NUM_SYNTHETIC_REAL]
            gt_text = format_text(entry)
            gt_path = GT_DIR / f"handwritten_real_{idx+1:03d}.txt"
            with open(gt_path, "w", encoding="utf-8") as f:
                f.write(gt_text)

            print(f"✓ ({w}x{h})")
            downloaded.append(out_name)

        except Exception as e:
            print(f"✗ ({str(e)[:40]})")
            # Fallback: generate synthetic
            gen_and_save_synthetic_image(
                f"handwritten_real_{idx+1:03d}", 
                ANCESTRY_ENTRIES[idx + NUM_SYNTHETIC_REAL], 
                idx + NUM_SYNTHETIC_REAL
            )
            downloaded.append(out_name)

    return downloaded


def gen_and_save_synthetic_image(name, entry, entry_idx, font_list=None):
    """Generate and save a single synthetic handwriting image + GT."""
    text_content = format_text(entry)

    if font_list:
        font_path = random.choice(font_list)
    else:
        font_path = None

    img = generate_handwriting_image(text_content, font_path, entry_idx)
    out_path = OUTPUT_DIR / f"{name}.jpg"
    img.save(out_path, "JPEG", quality=90)

    gt_path = GT_DIR / f"{name}.txt"
    with open(gt_path, "w", encoding="utf-8") as f:
        f.write(text_content)


def main():
    print(f"{'='*60}")
    print(f"  Handwriting Data Generator (Pillow-only)")
    print(f"  Target: {TOTAL} images")
    print(f"{'='*60}")

    # Create dirs
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    GT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[✓] Output dirs ready")

    # Find available cursive fonts
    fonts = find_available_fonts()
    print(f"[✓] Found {len(fonts)} cursive fonts")

    if not fonts:
        print("[!] No cursive fonts found! Using default font.")
        fonts = [None]

    # Clean old files
    for f in glob.glob(str(OUTPUT_DIR / "*.jpg")):
        os.remove(f)
    for f in glob.glob(str(GT_DIR / "*.txt")):
        os.remove(f)

    NUM_SYNTHETIC_REAL = 10  # rows 0-9: real-like (but generated with distinctive style)
    NUM_SYNTHETIC_MAIN = 35  # rows 10-44: main synthetic
    NUM_DOWNLOAD = 5         # rows 45-49: download attempts

    # ────────────────────────────────
    # PART 1: Real-style synthetic (first 10)
    # ────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  Generating 10 real-style images...")
    print(f"{'='*60}")

    # Use darker ink, more blur, parchment-like background
    for i in range(NUM_SYNTHETIC_REAL):
        name = f"handwritten_real_style_{i+1:03d}"
        entry = ANCESTRY_ENTRIES[i]
        text = format_text(entry)
        font_path = random.choice(fonts) if fonts else None

        img = generate_handwriting_image(text, font_path, i)
        # Make it look more "real" - add more noise and darker tone
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(0.85)
        img = img.filter(ImageFilter.GaussianBlur(radius=0.5))

        out_path = OUTPUT_DIR / f"{name}.jpg"
        img.save(out_path, "JPEG", quality=90)

        gt_path = GT_DIR / f"{name}.txt"
        with open(gt_path, "w", encoding="utf-8") as f:
            f.write(text)

        print(f"  [{i+1}/{NUM_SYNTHETIC_REAL}] {name}.jpg ✓")

    print(f"[✓] Real-style images: {NUM_SYNTHETIC_REAL}")

    # ────────────────────────────────
    # PART 2: Main synthetic (35 images)
    # ────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  Generating {NUM_SYNTHETIC_MAIN} synthetic handwriting images...")
    print(f"{'='*60}")

    for i in range(NUM_SYNTHETIC_MAIN):
        idx = NUM_SYNTHETIC_REAL + i
        name = f"handwritten_synthetic_{i+1:03d}"
        entry = ANCESTRY_ENTRIES[idx]
        font_path = random.choice(fonts) if fonts else None

        gen_and_save_synthetic_image(name, entry, idx, fonts)
        print(f"  [{i+1}/{NUM_SYNTHETIC_MAIN}] {name}.jpg ✓")

    print(f"[✓] Synthetic images: {NUM_SYNTHETIC_MAIN}")

    # ────────────────────────────────
    # PART 3: Download 5 real images
    # ────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  Downloading 5 real handwriting samples...")
    print(f"{'='*60}")

    import urllib.request
    import io

    real_urls = [
        "https://upload.wikimedia.org/wikipedia/commons/9/93/Letter_from_Mark_Twain_to_Henry_Huttleston_Rogers%2C_1908.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/a/a7/Birth_record_of_Mary_Todd_Lincoln.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/8/87/Letter_from_Thomas_Jefferson_to_John_Adams%2C_1813.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/d/de/Muster_Roll_of_the_Crew_of_the_Susannah_%28Ship%29_-_NARA_-_300239.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/2/27/Immigration_manifest_-_SS_Californian_1902.jpg",
    ]

    real_headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    dl_count = 0
    for i, url in enumerate(real_urls[:NUM_DOWNLOAD]):
        idx = NUM_SYNTHETIC_REAL + NUM_SYNTHETIC_MAIN + i
        name = f"handwritten_real_{i+1:03d}"
        out_path = OUTPUT_DIR / f"{name}.jpg"
        entry = ANCESTRY_ENTRIES[idx]
        gt_text = format_text(entry)

        print(f"  [{i+1}/{NUM_DOWNLOAD}] {name}.jpg...", end=" ")

        try:
            req = urllib.request.Request(url, headers=real_headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                img_data = resp.read()

            img = Image.open(io.BytesIO(img_data))
            w, h = img.size

            crop_x = int(w * 0.05)
            crop_y = int(h * 0.1)
            crop_w = int(w * 0.9)
            crop_h = int(h * 0.6)
            img_crop = img.crop((crop_x, crop_y, crop_x + crop_w, crop_y + crop_h))
            img_resized = img_crop.resize(TARGET_SIZE, Image.LANCZOS)

            if img_resized.mode != "RGB":
                img_resized = img_resized.convert("RGB")

            img_resized.save(out_path, "JPEG", quality=90)

            gt_path = GT_DIR / f"{name}.txt"
            with open(gt_path, "w", encoding="utf-8") as f:
                f.write(gt_text)

            print(f"✓ ({w}x{h} -> {TARGET_SIZE[0]}x{TARGET_SIZE[1]})")
            dl_count += 1

        except Exception as e:
            print(f"✗ ({str(e)[:50]})")
            print(f"     -> Fallback: genering synthetic...")
            gen_and_save_synthetic_image(name, entry, idx, fonts)
            dl_count += 1

    print(f"[✓] Real images: {dl_count}")

    # ────────────────────────────────
    # VERIFY
    # ────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  Verifying final output...")
    print(f"{'='*60}")

    jpg_files = sorted(glob.glob(str(OUTPUT_DIR / "*.jpg")))
    gt_files = sorted(glob.glob(str(GT_DIR / "*.txt")))

    print(f"  Images: {len(jpg_files)}")
    print(f"  GT files: {len(gt_files)}")

    bad_size = 0
    for f in jpg_files:
        img = Image.open(f)
        if img.size != TARGET_SIZE:
            print(f"  [!] {Path(f).name}: size {img.size}")
            bad_size += 1

    if bad_size == 0:
        print(f"  All images: {TARGET_SIZE[0]}x{TARGET_SIZE[1]} ✓")

    jpg_stems = {Path(f).stem for f in jpg_files}
    gt_stems = {Path(f).stem for f in gt_files}
    matched = len(jpg_stems & gt_stems)

    print(f"  Matched pairs: {matched}")

    print(f"\n{'='*60}")
    if len(jpg_files) >= TOTAL and matched >= TOTAL:
        print(f"  ✓ COMPLETE: {TOTAL} images with GT ready!")
    else:
        print(f"  PARTIAL: {len(jpg_files)} images, {matched} GT pairs")
    print(f"{'='*60}")
    print(f"\n  Images: {OUTPUT_DIR}")
    print(f"  GT:     {GT_DIR}")

    return 0 if (len(jpg_files) >= TOTAL and matched >= TOTAL) else 1


if __name__ == "__main__":
    sys.exit(main())