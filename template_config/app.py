from __future__ import annotations

import os
import uuid
from pathlib import Path

from flask import Flask, jsonify, request, render_template, send_from_directory, url_for

from form_template import FormTemplate, FormField, BBox, FieldType

app = Flask(__name__)

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / ".." / "data"
TEMPLATES_DIR = DATA_DIR / "templates"
FORMS_DIR = DATA_DIR / "forms"
UPLOADS_DIR = DATA_DIR / "uploads"

TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
FORMS_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


def list_templates() -> list[dict]:
    templates = []
    for f in sorted(TEMPLATES_DIR.glob("*.json")):
        try:
            tpl = FormTemplate.load(f)
            templates.append({
                "name": tpl.template_name,
                "filename": f.name,
                "image": tpl.template_image,
                "fields_count": len(tpl.fields),
            })
        except Exception:
            pass
    return templates


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/templates", methods=["GET"])
def api_list_templates():
    return jsonify(list_templates())


@app.route("/api/templates/<filename>", methods=["GET"])
def api_get_template(filename: str):
    filepath = TEMPLATES_DIR / filename
    if not filepath.exists():
        return jsonify({"error": "Template not found"}), 404
    tpl = FormTemplate.load(filepath)
    return jsonify(tpl.to_dict())


@app.route("/api/templates", methods=["POST"])
def api_save_template():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    tpl = FormTemplate.from_dict(data)
    filename = data.get("filename", f"{tpl.template_name}.json")
    if not filename.endswith(".json"):
        filename += ".json"

    tpl.save(TEMPLATES_DIR / filename)
    return jsonify({"status": "ok", "filename": filename})


@app.route("/api/templates/<filename>", methods=["DELETE"])
def api_delete_template(filename: str):
    filepath = TEMPLATES_DIR / filename
    if filepath.exists():
        filepath.unlink()
    return jsonify({"status": "ok"})


@app.route("/api/upload", methods=["POST"])
def api_upload_image():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    ext = Path(file.filename).suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"):
        return jsonify({"error": f"Unsupported format: {ext}"}), 400

    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = UPLOADS_DIR / filename
    file.save(str(filepath))

    # Get image dimensions
    from PIL import Image
    img = Image.open(filepath)
    w, h = img.size

    return jsonify({
        "status": "ok",
        "filename": filename,
        "url": url_for("api_serve_upload", filename=filename),
        "width": w,
        "height": h,
    })


@app.route("/api/uploads/<filename>")
def api_serve_upload(filename: str):
    # Try uploads first, fallback to forms
    upload_path = UPLOADS_DIR / filename
    if upload_path.exists():
        return send_from_directory(str(UPLOADS_DIR), filename)
    return send_from_directory(str(FORMS_DIR), filename)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting Form Template GUI at http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=True)
