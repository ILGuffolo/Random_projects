
import zlib

from .base import CompressionAlgorithm


class ZlibCompressor(CompressionAlgorithm):
    name = "zlib"
    description = "Standard-library DEFLATE compression."

    def __init__(self, level=6):
        self.level = level

    def compress(self, data: bytes) -> bytes:
        return zlib.compress(data, self.level)

    def decompress(self, data: bytes) -> bytes:
        return zlib.decompress(data)
