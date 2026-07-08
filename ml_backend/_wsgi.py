import sys
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
from label_studio_ml.api import init_app
from ml_backend.model import HandwritingOCRModel

app = init_app(model_class=HandwritingOCRModel)

if __name__ == "__main__":
    import os
    port = int(os.environ.get("ML_PORT", 9090))
    print(f"Starting Label Studio ML backend at http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=True)
