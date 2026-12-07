"""Visualization branch: whole-APK byte image and CNN probability."""
import numpy as np
from PIL import Image

IMAGE_SIZE = 128


def apk_to_image(apk_path):
    """Read every byte of the APK, reshape it into a square grayscale image,
    resize it to 128x128 and repeat it over three channels (Section 3.3.1)."""
    with open(apk_path, "rb") as fh:
        data = np.frombuffer(fh.read(), dtype=np.uint8)
    side = int(np.ceil(np.sqrt(len(data))))
    padded = np.pad(data, (0, side * side - len(data)), "constant")
    gray = Image.fromarray(padded.reshape(side, side))
    rgb = gray.resize((IMAGE_SIZE, IMAGE_SIZE)).convert("RGB")
    return np.asarray(rgb).reshape(1, IMAGE_SIZE, IMAGE_SIZE, 3)


class VisualBranch:
    def __init__(self, model_path):
        from tensorflow.keras.models import load_model

        self.model = load_model(model_path)

    def predict(self, apk_path):
        """Return the malware probability p_v."""
        return float(self.model.predict(apk_to_image(apk_path), verbose=0)[0][0])
