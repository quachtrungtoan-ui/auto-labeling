import sys
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
import easyocr
import cv2
import numpy as np
img = np.ones((100, 400, 3), dtype=np.uint8) * 255
font = cv2.FONT_HERSHEY_SIMPLEX
cv2.putText(img, "Hello World 123", (20, 60), font, 1.2, (0, 0, 0), 2)
cv2.imwrite(str(BASE_DIR / "data" / "test_ocr.png"), img)
print("Loading EasyOCR reader (CPU)...")
reader = easyocr.Reader(["en"], gpu=False, verbose=False)
print("EasyOCR loaded OK")
results = reader.readtext(str(BASE_DIR / "data" / "test_ocr.png"))
print(f"Result: {results}")
hw_dir = BASE_DIR / "data" / "test_handwriting"
samples = sorted(hw_dir.glob("sample_*.jpg"))
if samples:
    sample = samples[0]
    print(f"Testing on: {sample.name}")
    hw_results = reader.readtext(str(sample))
    print(f"Result: {hw_results}")
print("EasyOCR test completed!")
