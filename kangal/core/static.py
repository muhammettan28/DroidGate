"""Static branch: manifest features and dense-network probability."""
import logging
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

# Five manifest feature groups: (regular expression, vocabulary file)
FEATURE_GROUPS = [
    (r"permission\.([\w.]+)", "1_List_Permissions.csv"),
    (r"service\.([\w.]+)", "2_List_Services.csv"),
    (r"action\.([\w.]+)", "3_List_Actions.csv"),
    (r"category\.([\w.]+)", "4_List_Categories.csv"),
    (r'meta-data android:name="([^"]+)"', "5_List_Metadata.csv"),
]

# Value returned when the manifest cannot be decoded (fail-closed, Section 3.1).
FAIL_CLOSED = 1.0


def _find_aapt2():
    found = shutil.which("aapt2")
    if found:
        return found
    import os

    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if sdk:
        tools = Path(sdk) / "build-tools"
        if tools.is_dir():
            for version in sorted(tools.iterdir(), reverse=True):
                candidate = version / "aapt2"
                if candidate.exists():
                    return str(candidate)
    return None


def read_manifest(apk_path, apktool="apktool"):
    """Decode AndroidManifest.xml with apktool; fall back to aapt2."""
    with zipfile.ZipFile(apk_path) as archive:
        if "AndroidManifest.xml" not in archive.namelist():
            raise RuntimeError("AndroidManifest.xml not found")

    with tempfile.TemporaryDirectory(prefix="kangal_") as tmp:
        out_dir = Path(tmp) / "decoded"
        result = subprocess.run(
            [apktool, "d", str(apk_path), "-o", str(out_dir), "-f", "--quiet"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        manifest = out_dir / "AndroidManifest.xml"
        if result.returncode == 0 and manifest.exists():
            return manifest.read_text(encoding="utf-8", errors="ignore")

    aapt2 = _find_aapt2()
    if aapt2:
        result = subprocess.run(
            [aapt2, "dump", "xmltree", "--file", "AndroidManifest.xml", str(apk_path)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30, check=False,
        )
        if result.stdout.strip() and "error:" not in result.stdout:
            return result.stdout

    raise RuntimeError("manifest could not be decoded")


class StaticBranch:
    def __init__(self, model_path, feature_names_path, lists_dir, apktool="apktool"):
        from tensorflow.keras.models import load_model

        self.model = load_model(model_path)
        self.apktool = apktool
        names = Path(feature_names_path).read_text(encoding="utf-8").splitlines()
        self.index = {name: i for i, name in enumerate(names)}
        self.n_features = len(names)
        self.vocabularies = []
        for pattern, filename in FEATURE_GROUPS:
            with open(Path(lists_dir) / filename, encoding="utf-8") as fh:
                vocab = [line.strip() for line in fh]
            columns = [self.index.get(name) for name in vocab]
            self.vocabularies.append((re.compile(pattern), vocab, columns))

    def features(self, apk_path):
        """Binary vector over the 97,366 manifest features.

        The groups are applied in order and a name that occurs in several
        vocabularies takes the value of the last one, as in the feature files
        the model was trained on."""
        manifest = read_manifest(apk_path, self.apktool)
        vector = np.zeros((1, self.n_features), dtype=np.int8)
        for regex, vocab, columns in self.vocabularies:
            found = set(regex.findall(manifest))
            for name, col in zip(vocab, columns):
                if col is not None:
                    vector[0, col] = 1 if name in found else 0
        return vector

    def predict(self, apk_path):
        """Return the malware probability p_s, or 1.0 if the manifest cannot
        be decoded."""
        try:
            vector = self.features(apk_path)
        except Exception as exc:  # corrupt archive, decoder failure, timeout
            logger.error("static features failed for %s: %s", apk_path, exc)
            return FAIL_CLOSED
        return float(self.model.predict(vector, verbose=0)[0, 0])
