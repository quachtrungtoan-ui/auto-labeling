import sys
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
from urllib.parse import urlparse
from label_studio_ml.model import LabelStudioMLBase
from label_studio_ml.utils import get_image_local_path
import cv2
from ocr_engine.engine import OCREngine
from template_config.form_template import FormTemplate

class HandwritingOCRModel(LabelStudioMLBase):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ocr = OCREngine(["en"], use_gpu=False)
        self.templates: dict[str, FormTemplate] = {}
        self._load_templates()

    def _load_templates(self):
        templates_dir = BASE_DIR / "data" / "templates"
        if templates_dir.exists():
            for tpl_file in sorted(templates_dir.glob("*.json")):
                try:
                    tpl = FormTemplate.load(tpl_file)
                    self.templates[tpl.template_name] = tpl
                    print(f"  Loaded: {tpl.template_name} ({len(tpl.fields)} fields)")
                except Exception as e:
                    print(f"  Failed {tpl_file.name}: {e}")

    def _get_image(self, image_url):
        p = urlparse(str(image_url))
        if p.scheme in ("http", "https", "file"):
            local = get_image_local_path(image_url)
            return cv2.imread(str(local))
        path = Path(str(image_url))
        if path.exists():
            return cv2.imread(str(path))
        if (BASE_DIR / path.name).exists():
            return cv2.imread(str(BASE_DIR / path.name))
        return None

    def predict(self, tasks, context=None, **kwargs):
        predictions = []
        for task in tasks:
            predictions.append(self._predict_task(task))
        return predictions

    def _predict_task(self, task):
        data = task.get("data", {})
        image_url = data.get("image", data.get("ocr", ""))
        template_name = data.get("template_name", "")
        if not image_url:
            return {"result": [], "score": 0}
        image = self._get_image(image_url)
        if image is None:
            return {"result": [], "score": 0}
        template = self.templates.get(template_name)
        if not template and self.templates:
            template = list(self.templates.values())[0]
        if not template:
            return {"result": [], "score": 0}
        results = []
        total_conf = 0.0
        for field in template.fields:
            ocr_r = self.ocr.get_field_text(image, field.bbox.to_dict())
            results.append({
                "from_name": field.name,
                "to_name": "image",
                "type": "textarea",
                "value": {"text": [ocr_r.text]},
                "confidence": ocr_r.confidence,
            })
            total_conf += ocr_r.confidence
        avg_conf = total_conf / max(len(results), 1)
        return {"result": results, "score": avg_conf, "model_version": "handwriting-ocr-v1"}

if __name__ == "__main__":
    print("Testing ML Backend...")
    model = HandwritingOCRModel()
    task = {
        "id": 1,
        "data": {
            "image": str(BASE_DIR / "data" / "uploads" / "registration_form.png"),
            "template_name": "registration_form",
        }
    }
    preds = model.predict([task])
    print(f"\nResults:")
    for r in preds[0]["result"]:
        print(f"  {r['from_name']}: '{r['value']['text'][0]}' (conf: {r['confidence']:.2f})")
    print(f"  Overall: {preds[0]['score']:.3f}")
