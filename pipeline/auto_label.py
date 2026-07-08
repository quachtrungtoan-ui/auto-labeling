"""
Auto-labeling pipeline: connects to Label Studio API,
runs OCR predictions, and submits pre-annotations.
"""
from __future__ import annotations

import json
import os
import time
import sys
from pathlib import Path

import requests

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from ocr_engine.engine import OCREngine
from template_config.form_template import FormTemplate


class AutoLabelPipeline:
    def __init__(
        self,
        label_studio_url: str = "http://localhost:8080",
        api_key: str = "",
        template_name: str = "",
        confidence_threshold: float = 0.5,
        poll_interval: int = 10,
    ):
        self.ls_url = label_studio_url.rstrip("/")
        self.api_key = api_key
        self.template_name = template_name
        self.conf_threshold = confidence_threshold
        self.poll_interval = poll_interval

        self.ocr = OCREngine(["en"], use_gpu=False)

        # Load template
        self.template: FormTemplate | None = None
        if template_name:
            tpl_path = BASE_DIR / "data" / "templates" / f"{template_name}.json"
            if tpl_path.exists():
                self.template = FormTemplate.load(tpl_path)
                print(f"Loaded template: {self.template.template_name} ({len(self.template.fields)} fields)")

        self._headers = {"Authorization": f"Token {api_key}"} if api_key else {}

    def get_pending_tasks(self, project_id: int = 1) -> list[dict]:
        url = f"{self.ls_url}/api/projects/{project_id}/tasks"
        params = {"page_size": 100}
        try:
            r = requests.get(url, headers=self._headers, params=params, timeout=10)
            if r.status_code == 200:
                tasks = r.json()
                # Filter: only tasks without annotations
                pending = [t for t in tasks if not t.get("annotations")]
                return pending
            else:
                print(f"API error: {r.status_code} - {r.text[:200]}")
                return []
        except Exception as e:
            print(f"Connection error: {e}")
            return []

    def process_task(self, task: dict) -> list[dict]:
        data = task.get("data", {})
        image_url = data.get("image", "")
        if not image_url or not self.template:
            return []

        # Download image
        if image_url.startswith("http"):
            try:
                r = requests.get(image_url, timeout=30)
                img_bytes = r.content
                import cv2
                import numpy as np
                img_array = np.frombuffer(img_bytes, np.uint8)
                image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
            except Exception as e:
                print(f"Failed to download image: {e}")
                return []
        else:
            import cv2
            path = Path(image_url.replace("file://", ""))
            if not path.exists():
                return []
            image = cv2.imread(str(path))

        if image is None:
            return []

        results = []
        for field in self.template.fields:
            ocr_result = self.ocr.get_field_text(image, field.bbox.to_dict())
            results.append({
                "from_name": field.name,
                "to_name": "image",
                "type": "textarea",
                "value": {"text": [ocr_result.text]},
                "confidence": round(ocr_result.confidence, 4),
            })

        return results

    def submit_predictions(self, task_id: int, results: list[dict], score: float):
        url = f"{self.ls_url}/api/tasks/{task_id}/annotations"
        payload = {
            "result": results,
            "score": score,
            "model_version": "auto-labeling-v1",
            "was_cancelled": False,
            "ground_truth": False,
        }
        try:
            r = requests.post(url, headers=self._headers, json=payload, timeout=10)
            if r.status_code in (200, 201):
                print(f"  Submitted {len(results)} fields for task {task_id}")
            else:
                print(f"  Submit error for task {task_id}: {r.status_code}")
        except Exception as e:
            print(f"  Submit exception: {e}")

    def run_once(self, project_id: int = 1):
        print(f"\nChecking for pending tasks in project {project_id}...")
        tasks = self.get_pending_tasks(project_id)
        print(f"  Found {len(tasks)} pending tasks")

        for task in tasks:
            task_id = task.get("id")
            print(f"  Processing task {task_id}...")
            results = self.process_task(task)
            if results:
                avg_conf = sum(r["confidence"] for r in results) / len(results)
                print(f"  OCR results: avg_conf={avg_conf:.3f}, threshold={self.conf_threshold}")
                if avg_conf >= self.conf_threshold:
                    self.submit_predictions(task_id, results, avg_conf)
                else:
                    print(f"  Skipped task {task_id}: low confidence ({avg_conf:.3f})")

    def run_loop(self, project_id: int = 1):
        print(f"Starting auto-label loop (poll every {self.poll_interval}s)")
        while True:
            try:
                self.run_once(project_id)
            except KeyboardInterrupt:
                print("Stopped.")
                break
            except Exception as e:
                print(f"Error in loop: {e}")
            time.sleep(self.poll_interval)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Auto-labeling pipeline")
    parser.add_argument("--ls-url", default=os.environ.get("LS_URL", "http://localhost:8080"))
    parser.add_argument("--api-key", default=os.environ.get("LS_API_KEY", ""))
    parser.add_argument("--template", default=os.environ.get("TEMPLATE_NAME", "registration_form"))
    parser.add_argument("--project", type=int, default=int(os.environ.get("LS_PROJECT_ID", "1")))
    parser.add_argument("--threshold", type=float, default=float(os.environ.get("CONF_THRESHOLD", "0.5")))
    parser.add_argument("--interval", type=int, default=int(os.environ.get("POLL_INTERVAL", "10")))
    parser.add_argument("--once", action="store_true", help="Run once then exit")

    args = parser.parse_args()
    pipeline = AutoLabelPipeline(
        label_studio_url=args.ls_url,
        api_key=args.api_key,
        template_name=args.template,
        confidence_threshold=args.threshold,
        poll_interval=args.interval,
    )
    if args.once:
        pipeline.run_once(args.project)
    else:
        pipeline.run_loop(args.project)
