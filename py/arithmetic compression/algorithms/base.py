
from abc import ABC, abstractmethod


class CompressionAlgorithm(ABC):
    """Base interface for every compression algorithm."""

    name = "unnamed"
    description = "No description provided."

    @abstractmethod
    def compress(self, data: bytes) -> bytes:
        """Compress bytes and return the encoded representation."""
        pass

    @abstractmethod
    def decompress(self, data: bytes) -> bytes:
        """Restore the original bytes."""
        pass

    def get_info(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
        }
