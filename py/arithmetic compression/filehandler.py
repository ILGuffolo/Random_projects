
from pathlib import Path
import hashlib
import mimetypes


class FileHandler:
    def __init__(self, input_dir="data/input", output_dir="data/output"):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)

        self.input_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def read_file(self, path):
        path = Path(path)

        if not path.exists():
            raise FileNotFoundError(path)

        if not path.is_file():
            raise ValueError("Input path is not a file.")

        return path.read_bytes()

    def write_file(self, path, data):
        path = Path(path)

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

        return path

    def save_compressed(self, original_path, data):
        original_path = Path(original_path)

        output_path = self.output_dir / (
            original_path.name + ".aclab"
        )

        return self.write_file(output_path, data)

    def save_decompressed(self, original_name, data):
        original_name = Path(original_name).name

        output_path = self.output_dir / (
            "restored_" + original_name
        )

        return self.write_file(output_path, data)

    @staticmethod
    def get_metadata(path):
        path = Path(path)
        data = path.read_bytes()

        mime_type, _ = mimetypes.guess_type(str(path))

        return {
            "name": path.name,
            "extension": path.suffix,
            "size": len(data),
            "mime_type": mime_type or "unknown",
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    @staticmethod
    def get_hash(data):
        return hashlib.sha256(data).hexdigest()

    @staticmethod
    def verify_integrity(original, restored):
        return (
            FileHandler.get_hash(original)
            == FileHandler.get_hash(restored)
        )
