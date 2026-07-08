"""
Generate 50 handwritten English text images + synthetic form images for testing.

Uses trdg (Text Recognition Data Generator) for handwritten samples,
then composes them into structured forms with ROI definitions.
"""
from __future__ import annotations

import json
import random
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
HANDWRITING_DIR = DATA_DIR / "test_handwriting"
FORMS_DIR = DATA_DIR / "forms"
TEMPLATES_DIR = DATA_DIR / "templates"
SCRIPTS_DIR = BASE_DIR / "scripts"

HANDWRITING_DIR.mkdir(parents=True, exist_ok=True)
FORMS_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42
random.seed(SEED)
np.random.seed(SEED)

# English words commonly found in forms
FIRST_NAMES = ["John", "Jane", "Michael", "Sarah", "David", "Emily", "James",
               "Anna", "Robert", "Lisa", "William", "Mary", "Thomas", "Patricia"]
LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia",
              "Miller", "Davis", "Rodriguez", "Martinez", "Wilson", "Anderson"]
STREETS = ["Oak St", "Maple Ave", "Elm Rd", "Pine Ln", "Cedar Dr",
           "Birch Way", "Walnut Blvd", "Cherry Ct", "Willow Dr", "Ash Rd"]
CITIES = ["Springfield", "Riverside", "Fairview", "Madison", "Georgetown",
          "Clinton", "Burlington", "Franklin", "Bristol", "Lexington"]
STATES = ["CA", "NY", "TX", "FL", "IL", "PA", "OH", "GA", "NC", "MI"]
PHONES = [f"({random.randint(200,999)}) {random.randint(100,999)}-{random.randint(1000,9999)}"
          for _ in range(100)]
DATES = [f"{random.randint(1,12):02d}/{random.randint(1,28):02d}/{random.randint(1960,2000)}"
         for _ in range(100)]
NUMBERS = [str(random.randint(10000, 99999)) for _ in range(100)]


def generate_handwriting_samples(count: int = 50):
    """Generate handwritten text images using trdg."""
    texts = []
    for _ in range(count):
        word_type = random.choice(["name", "address", "phone", "date", "number", "phrase"])
        if word_type == "name":
            text = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        elif word_type == "address":
            num = random.randint(100, 9999)
            st = random.choice(STREETS)
            text = f"{num} {st}"
        elif word_type == "phone":
            text = random.choice(PHONES)
        elif word_type == "date":
            text = random.choice(DATES)
        elif word_type == "number":
            text = random.choice(NUMBERS)
        else:
            words = random.sample(
                ["the", "quick", "brown", "fox", "lorem", "ipsum", "dolor",
                 "sample", "text", "hello", "world", "thank", "you", "please",
                 "confirm", "sign", "date", "here"],
                random.randint(2, 4)
            )
            text = " ".join(words)

        texts.append(text)

    # Save texts for ground truth
    gt_path = HANDWRITING_DIR / "ground_truth.txt"
    with open(gt_path, "w", encoding="utf-8") as f:
        for i, t in enumerate(texts):
            f.write(f"sample_{i:04d}.jpg\t{t}\n")

    # Generate images using trdg
    dict_path = HANDWRITING_DIR / "dict.txt"
    with open(dict_path, "w", encoding="utf-8") as f:
        for t in texts:
            f.write(t + "\n")

    try:
        subprocess.run([
            sys.executable, "-m", "trdg",
            "-c", str(count),
            "--output_dir", str(HANDWRITING_DIR),
            "--dict", str(dict_path),
            "--handwritten",
            "--format", "jpg",
            "-w", "5", "-hw", "0.8",
            "-r", "1",
            "-bl", "1",
            "-tc", "#000000",
            "-rk", "1",
        ], check=True, timeout=120)
        print(f"Generated {count} handwriting samples via trdg")
    except Exception as e:
        print(f"trdg failed ({e}), using PIL fallback...")
        generate_handwriting_fallback(texts)

    # Clean up dict
    dict_path.unlink(missing_ok=True)
    print(f"Saved ground truth to {gt_path}")


def generate_handwriting_fallback(texts):
    """Fallback: render text with PIL if trdg is unavailable."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import os

    font_dir = Path(r"C:\Windows\Fonts")
    handwriting_fonts = [
        font_dir / "SEGWPRI.TTF",
        font_dir / "SEGOEPR.TTF",
        font_dir / "SEGOESC.TTF",
        font_dir / "VIVALDII.TTF",
        font_dir / "FRSCRIPT.TTF",
        font_dir / "MVBOLI.TTF",
        font_dir / "COPRGTB.TTF",
        font_dir / "GABRIOLA.TTF",
        font_dir / "PALSCRI.TTF",
    ]

    available = [f for f in handwriting_fonts if f.exists()]
    if not available:
        available = list(font_dir.glob("*.ttf"))[:5]

    for i, text in enumerate(texts):
        font_path = str(random.choice(available))
        font_size = random.randint(28, 42)
        try:
            font = ImageFont.truetype(font_path, font_size)
        except Exception:
            font = ImageFont.load_default()

        dummy = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        bbox = dummy.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0] + 20
        th = bbox[3] - bbox[1] + 20

        img = Image.new("RGB", (int(tw), int(th)), "white")
        draw = ImageDraw.Draw(img)

        x_offset = random.randint(0, 5)
        y_offset = random.randint(0, 5)
        draw.text((x_offset, y_offset), text, fill="black", font=font)

        # Add slight rotation
        angle = random.uniform(-2, 2)
        img = img.rotate(angle, expand=True, fillcolor="white")

        # Add noise
        img_array = np.array(img)
        noise = np.random.randint(0, 20, img_array.shape, dtype=np.uint8)
        img_array = cv2.add(img_array, noise)
        img_array = np.clip(img_array, 0, 255).astype(np.uint8)
        img = Image.fromarray(img_array)

        # Save
        img = img.convert("RGB")
        img.save(HANDWRITING_DIR / f"sample_{i:04d}.jpg", "JPEG", quality=90)

    print(f"Generated {len(texts)} handwriting samples via PIL fallback")


def create_synthetic_form(output_name: str, fields: list[dict],
                          form_width: int = 800, form_height: int = 600):
    """Create a synthetic form image with handwritten text filled in fields."""
    img = np.ones((form_height, form_width, 3), dtype=np.uint8) * 255

    # Draw form border
    cv2.rectangle(img, (0, 0), (form_width - 1, form_height - 1), (200, 200, 200), 2)

    # Draw title
    title = "REGISTRATION FORM"
    font = cv2.FONT_HERSHEY_SIMPLEX
    title_size = cv2.getTextSize(title, font, 0.8, 2)[0]
    cx = (form_width - title_size[0]) // 2
    cv2.putText(img, title, (cx, 35), font, 0.8, (80, 80, 80), 2)

    field_data = {}
    for i, field in enumerate(fields):
        x, y, w, h = field["x"], field["y"], field["w"], field["h"]
        name = field["name"]

        # Draw label
        cv2.putText(img, field.get("label", name) + ":", (x, y - 8),
                    font, 0.45, (100, 100, 100), 1)

        # Draw field rectangle
        cv2.rectangle(img, (x, y), (x + w, y + h), (180, 180, 180), 1)

        # Pick a random handwriting sample and paste it
        sample_files = sorted(HANDWRITING_DIR.glob("sample_*.jpg"))
        if sample_files:
            sample_path = random.choice(sample_files)
            hw = cv2.imread(str(sample_path))
            if hw is not None:
                hw_h, hw_w = hw.shape[:2]
                aspect = hw_w / hw_h
                fit_w = w - 6
                fit_h = h - 6
                if fit_w / fit_h > aspect:
                    new_h = fit_h
                    new_w = int(fit_h * aspect)
                else:
                    new_w = fit_w
                    new_h = int(fit_w / aspect)
                new_w = max(10, new_w)
                new_h = max(10, new_h)
                hw_resized = cv2.resize(hw, (new_w, new_h))
                x_off = x + 3
                y_off = y + 3
                img[y_off:y_off + new_h, x_off:x_off + new_w] = hw_resized

        # Store reference to ground truth
        gt = HANDWRITING_DIR / "ground_truth.txt"
        gt_map = {}
        if gt.exists():
            for line in gt.read_text().strip().split("\n"):
                parts = line.split("\t")
                if len(parts) == 2:
                    gt_map[parts[0]] = parts[1]

        sample_name = sample_path.name if sample_files else ""
        field_data[name] = {
            "bbox": {"x": x, "y": y, "width": w, "height": h},
            "ground_truth": gt_map.get(sample_name, ""),
        }

    # Save form image
    output_path = FORMS_DIR / f"{output_name}.png"
    cv2.imwrite(str(output_path), img)
    print(f"Saved form: {output_path}")

    return field_data


def create_templates():
    """Create form templates and save as JSON configs."""
    form_defs = [
        {
            "name": "registration_form",
            "width": 800, "height": 600,
            "fields": [
                {"name": "full_name", "label": "Full Name", "x": 50, "y": 70, "w": 400, "h": 40},
                {"name": "date_of_birth", "label": "Date of Birth", "x": 500, "y": 70, "w": 200, "h": 40},
                {"name": "address", "label": "Address", "x": 50, "y": 140, "w": 650, "h": 40},
                {"name": "city", "label": "City", "x": 50, "y": 210, "w": 300, "h": 40},
                {"name": "state", "label": "State", "x": 400, "y": 210, "w": 100, "h": 40},
                {"name": "zip_code", "label": "ZIP Code", "x": 550, "y": 210, "w": 150, "h": 40},
                {"name": "phone", "label": "Phone", "x": 50, "y": 280, "w": 250, "h": 40},
                {"name": "email", "label": "Email", "x": 350, "y": 280, "w": 350, "h": 40},
                {"name": "occupation", "label": "Occupation", "x": 50, "y": 350, "w": 300, "h": 40},
                {"name": "signature", "label": "Signature", "x": 50, "y": 440, "w": 400, "h": 60},
                {"name": "date", "label": "Date", "x": 500, "y": 440, "w": 200, "h": 40},
            ]
        },
        {
            "name": "survey_form",
            "width": 700, "height": 500,
            "fields": [
                {"name": "respondent_name", "label": "Name", "x": 40, "y": 60, "w": 350, "h": 40},
                {"name": "age", "label": "Age", "x": 450, "y": 60, "w": 100, "h": 40},
                {"name": "feedback", "label": "Feedback", "x": 40, "y": 140, "w": 600, "h": 80},
                {"name": "rating", "label": "Rating (1-10)", "x": 40, "y": 260, "w": 150, "h": 40},
                {"name": "signature", "label": "Signature", "x": 40, "y": 360, "w": 400, "h": 50},
                {"name": "date", "label": "Date", "x": 480, "y": 360, "w": 160, "h": 40},
            ]
        },
        {
            "name": "application_form",
            "width": 850, "height": 650,
            "fields": [
                {"name": "first_name", "label": "First Name", "x": 50, "y": 80, "w": 300, "h": 40},
                {"name": "last_name", "label": "Last Name", "x": 400, "y": 80, "w": 300, "h": 40},
                {"name": "address", "label": "Address", "x": 50, "y": 160, "w": 700, "h": 40},
                {"name": "phone", "label": "Phone", "x": 50, "y": 240, "w": 250, "h": 40},
                {"name": "email", "label": "Email", "x": 350, "y": 240, "w": 400, "h": 40},
                {"name": "education", "label": "Education", "x": 50, "y": 320, "w": 350, "h": 40},
                {"name": "experience_years", "label": "Years Exp.", "x": 450, "y": 320, "w": 150, "h": 40},
                {"name": "previous_employer", "label": "Prev. Employer", "x": 50, "y": 400, "w": 400, "h": 40},
                {"name": "position", "label": "Position", "x": 500, "y": 400, "w": 250, "h": 40},
                {"name": "signature", "label": "Signature", "x": 50, "y": 500, "w": 450, "h": 50},
                {"name": "date", "label": "Date", "x": 550, "y": 500, "w": 200, "h": 40},
            ]
        },
    ]

    for form_def in form_defs:
        field_data = create_synthetic_form(
            output_name=form_def["name"],
            fields=form_def["fields"],
            form_width=form_def["width"],
            form_height=form_def["height"],
        )

        # Create template config
        template = {
            "template_name": form_def["name"],
            "template_image": f"{form_def['name']}.png",
            "original_image_width": form_def["width"],
            "original_image_height": form_def["height"],
            "fields": [],
        }

        for fd in form_def["fields"]:
            name = fd["name"]
            template["fields"].append({
                "id": f"field_{name}",
                "name": name,
                "type": "text",
                "bbox": field_data[name]["bbox"],
            })

        # Save template JSON
        tpl_path = TEMPLATES_DIR / f"{form_def['name']}.json"
        with open(tpl_path, "w", encoding="utf-8") as f:
            json.dump(template, f, ensure_ascii=False, indent=2)
        print(f"Saved template: {tpl_path}")

        # Save ground truth
        gt_path = FORMS_DIR / f"{form_def['name']}_ground_truth.json"
        with open(gt_path, "w", encoding="utf-8") as f:
            json.dump(field_data, f, ensure_ascii=False, indent=2)
        print(f"Saved ground truth: {gt_path}")


if __name__ == "__main__":
    print("=" * 60)
    print("Generating test data for auto-labeling project")
    print("=" * 60)

    print("\n[1/3] Generating handwriting samples...")
    generate_handwriting_samples(50)

    print("\n[2/3] Creating synthetic forms...")
    create_templates()

    print("\n[3/3] Summary:")
    hw_files = list(HANDWRITING_DIR.glob("sample_*.jpg"))
    form_files = list(FORMS_DIR.glob("*.png"))
    tpl_files = list(TEMPLATES_DIR.glob("*.json"))
    print(f"  - Handwriting images: {len(hw_files)}")
    print(f"  - Form images: {len(form_files)}")
    print(f"  - Template configs: {len(tpl_files)}")
    print(f"\nDone! Place generated forms in template_config/data/forms/")
    print(f"Or serve directly via the Flask GUI.")
