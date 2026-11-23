
import struct

from .base import CompressionAlgorithm


class BitWriter:
    def __init__(self):
        self.buffer = bytearray()
        self.current = 0
        self.bits = 0

    def write_bit(self, bit):
        self.current = (self.current << 1) | bit
        self.bits += 1

        if self.bits == 8:
            self.buffer.append(self.current)
            self.current = 0
            self.bits = 0

    def finish(self):
        if self.bits:
            self.current <<= (8 - self.bits)
            self.buffer.append(self.current)

        return bytes(self.buffer)


class BitReader:
    def __init__(self, data):
        self.data = data
        self.position = 0

    def read_bit(self):
        byte_index = self.position // 8

        if byte_index >= len(self.data):
            self.position += 1
            return 0

        bit_index = 7 - (self.position % 8)
        self.position += 1

        return (self.data[byte_index] >> bit_index) & 1


class ArithmeticCompressor(CompressionAlgorithm):
    name = "arithmetic"
    description = "Static-model integer arithmetic coding."

    MAGIC = b"AR01"

    MAX = (1 << 32) - 1
    HALF = 1 << 31
    FIRST_QTR = 1 << 30
    THIRD_QTR = 3 << 30

    MAX_TOTAL = 32768

    def _build_frequencies(self, data):
        counts = [0] * 256

        for byte in data:
            counts[byte] += 1

        total = sum(counts)

        if total <= self.MAX_TOTAL:
            return counts

        # Scale frequencies while ensuring every occurring symbol
        # retains a nonzero frequency.
        frequencies = [0] * 256

        for i, count in enumerate(counts):
            if count:
                frequencies[i] = max(
                    1,
                    count * self.MAX_TOTAL // total
                )

        return frequencies

    def _cumulative(self, frequencies):
        cumulative = [0]

        for frequency in frequencies:
            cumulative.append(cumulative[-1] + frequency)

        return cumulative

    def compress(self, data: bytes) -> bytes:
        if not isinstance(data, bytes):
            raise TypeError("Input must be bytes.")

        frequencies = self._build_frequencies(data)

        header = (
            self.MAGIC
            + struct.pack(">Q", len(data))
            + struct.pack(">256I", *frequencies)
        )

        if not data:
            return header

        cumulative = self._cumulative(frequencies)
        total = cumulative[-1]

        low = 0
        high = self.MAX
        pending = 0

        writer = BitWriter()

        def output_bit_plus_follow(bit):
            nonlocal pending

            writer.write_bit(bit)

            for _ in range(pending):
                writer.write_bit(1 - bit)

            pending = 0

        for symbol in data:
            interval = high - low + 1

            high = (
                low
                + interval * cumulative[symbol + 1] // total
                - 1
            )

            low = (
                low
                + interval * cumulative[symbol] // total
            )

            while True:
                if high < self.HALF:
                    output_bit_plus_follow(0)

                elif low >= self.HALF:
                    output_bit_plus_follow(1)
                    low -= self.HALF
                    high -= self.HALF

                elif (
                    low >= self.FIRST_QTR
                    and high < self.THIRD_QTR
                ):
                    pending += 1
                    low -= self.FIRST_QTR
                    high -= self.FIRST_QTR

                else:
                    break

                low = low * 2
                high = high * 2 + 1

        pending += 1

        if low < self.FIRST_QTR:
            output_bit_plus_follow(0)
        else:
            output_bit_plus_follow(1)

        return header + writer.finish()

    def decompress(self, data: bytes) -> bytes:
        header_size = 4 + 8 + 256 * 4

        if len(data) < header_size:
            raise ValueError("Compressed data is incomplete.")

        if data[:4] != self.MAGIC:
            raise ValueError("Invalid arithmetic compression header.")

        original_size = struct.unpack(">Q", data[4:12])[0]

        frequencies = list(
            struct.unpack(">256I", data[12:header_size])
        )

        if original_size == 0:
            return b""

        if original_size > 100_000_000:
            raise ValueError("Declared output size exceeds safety limit.")

        if any(f > self.MAX_TOTAL + 256 for f in frequencies):
            raise ValueError("Invalid frequency table.")

        cumulative = self._cumulative(frequencies)
        total = cumulative[-1]

        if total == 0 or total > self.MAX_TOTAL + 256:
            raise ValueError("Invalid frequency total.")

        reader = BitReader(data[header_size:])

        low = 0
        high = self.MAX
        value = 0

        for _ in range(32):
            value = (value << 1) | reader.read_bit()

        output = bytearray()

        for _ in range(original_size):
            interval = high - low + 1

            scaled = (
                ((value - low + 1) * total - 1)
                // interval
            )

            # Find the symbol whose cumulative range contains
            # the scaled value.
            left = 0
            right = 256

            while left < right:
                middle = (left + right) // 2

                if cumulative[middle + 1] <= scaled:
                    left = middle + 1
                else:
                    right = middle

            symbol = left

            if (
                symbol >= 256
                or frequencies[symbol] == 0
            ):
                raise ValueError("Invalid arithmetic stream.")

            output.append(symbol)

            high = (
                low
                + interval * cumulative[symbol + 1] // total
                - 1
            )

            low = (
                low
                + interval * cumulative[symbol] // total
            )

            while True:
                if high < self.HALF:
                    pass

                elif low >= self.HALF:
                    value -= self.HALF
                    low -= self.HALF
                    high -= self.HALF

                elif (
                    low >= self.FIRST_QTR
                    and high < self.THIRD_QTR
                ):
                    value -= self.FIRST_QTR
                    low -= self.FIRST_QTR
                    high -= self.FIRST_QTR

                else:
                    break

                low = low * 2
                high = high * 2 + 1
                value = value * 2 + reader.read_bit()

        return bytes(output)
