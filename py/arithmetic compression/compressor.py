
import importlib
import inspect
import pkgutil
import algorithms

from algorithms.base import CompressionAlgorithm


class CompressorManager:
    MAGIC = b"ACLAB1"

    def __init__(self):
        self.algorithms = {}
        self.discover_algorithms()

    def register(self, algorithm):
        if not isinstance(algorithm, CompressionAlgorithm):
            raise TypeError("Invalid compression algorithm.")

        name = algorithm.name.lower()

        if not name or not name.isascii():
            raise ValueError("Algorithm name must be ASCII.")

        if len(name.encode("ascii")) > 255:
            raise ValueError("Algorithm name is too long.")

        if name in self.algorithms:
            raise ValueError(f"Algorithm '{name}' already registered.")

        self.algorithms[name] = algorithm

    def discover_algorithms(self):
        """Discover subclasses in the algorithms package."""

        for module_info in pkgutil.iter_modules(
            algorithms.__path__
        ):
            module = importlib.import_module(
                f"algorithms.{module_info.name}"
            )

            for _, obj in inspect.getmembers(
                module,
                inspect.isclass
            ):
                if (
                    obj is not CompressionAlgorithm
                    and issubclass(obj, CompressionAlgorithm)
                    and not inspect.isabstract(obj)
                ):
                    self.register(obj())

    def list_algorithms(self):
        return [
            algorithm.get_info()
            for algorithm in self.algorithms.values()
        ]

    def compress(self, data: bytes, algorithm_name: str) -> bytes:
        name = algorithm_name.lower()

        if name not in self.algorithms:
            raise ValueError(f"Unknown algorithm: {name}")

        algorithm = self.algorithms[name]
        compressed = algorithm.compress(data)

        encoded_name = name.encode("ascii")

        return (
            self.MAGIC
            + bytes([len(encoded_name)])
            + encoded_name
            + compressed
        )

    def decompress(self, data: bytes) -> bytes:
        if not data.startswith(self.MAGIC):
            raise ValueError("Not a valid Arithmetic Lab archive.")

        if len(data) < len(self.MAGIC) + 1:
            raise ValueError("Incomplete archive header.")

        name_length = data[len(self.MAGIC)]

        name_start = len(self.MAGIC) + 1
        payload_start = name_start + name_length

        if len(data) < payload_start:
            raise ValueError("Incomplete archive header.")

        try:
            name = data[name_start:payload_start].decode("ascii")
        except UnicodeDecodeError as exc:
            raise ValueError("Invalid algorithm identifier.") from exc

        if name not in self.algorithms:
            raise ValueError(
                f"Required algorithm '{name}' is not installed."
            )

        return self.algorithms[name].decompress(
            data[payload_start:]
        )
