import sys
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from dataclasses import dataclass, field
from typing import Optional
import numpy as np
import cv2


@dataclass
class OCRResult:
    text: str
    confidence: float
    bbox: list[list[float]] = field(default_factory=list)


class OCREngine:
    def __init__(self, languages: list[str] = None, use_gpu: bool = False):
        languages = languages or ["en"]
        print(f"Initializing EasyOCR reader (CPU)...")
        import easyocr
        self.reader = easyocr.Reader(languages, gpu=use_gpu, verbose=False)
        print(f"EasyOCR ready: languages={languages}, gpu={use_gpu}")

    def recognize(self, image_path: str | Path | np.ndarray) -> list[OCRResult]:
        results = self.reader.readtext(image_path)
        return [
            OCRResult(text=text, confidence=float(conf), bbox=box.tolist() if hasattr(box, "tolist") else box)
            for box, text, conf in results
        ]

    def recognize_field(self, image: np.ndarray) -> OCRResult:
        results = self.reader.readtext(image)
        if not results:
            return OCRResult(text="", confidence=0.0)
        best = max(results, key=lambda x: x[2])
        box, text, conf = best
        return OCRResult(text=text, confidence=float(conf), bbox=box.tolist() if hasattr(box, "tolist") else box)

    def recognize_crop(self, image: np.ndarray) -> OCRResult:
        h, w = image.shape[:2]
        if h < 10 or w < 10:
            return OCRResult(text="", confidence=0.0)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        rgb = cv2.cvtColor(thresh, cv2.COLOR_GRAY2RGB)
        return self.recognize_field(rgb)

    def get_field_text(self, image: np.ndarray, bbox: dict) -> OCRResult:
        x, y, w, h = int(bbox["x"]), int(bbox["y"]), int(bbox["width"]), int(bbox["height"])
        x, y = max(0, x), max(0, y)
        crop = image[y:y+h, x:x+w]
        if crop.size == 0:
            return OCRResult(text="", confidence=0.0)
        return self.recognize_crop(crop)


if __name__ == "__main__":
    print("Testing OCR Engine...")
    engine = OCREngine(["en"])
    img = cv2.imread(str(BASE_DIR / "data" / "test_ocr.png"))
    result = engine.recognize_field(img)
    print(f"Test image: {result}")

    form = cv2.imread(str(BASE_DIR / "data" / "forms" / "registration_form.png"))
    bbox = {"x": 50, "y": 70, "width": 400, "height": 40}
    result = engine.get_field_text(form, bbox)
    print(f"Registration form - full_name field: {result}")
