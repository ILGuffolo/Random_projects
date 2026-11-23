
import platform
import sys
import time
import tracemalloc
import statistics

from filehandler import FileHandler


class Tester:
    def __init__(self, compressor):
        self.compressor = compressor

    @staticmethod
    def environment_report():
        return {
            "python_version": sys.version,
            "platform": platform.platform(),
            "implementation": platform.python_implementation(),
        }

    def test_environment(self):
        print("\n--- Environment test ---")

        print("Python:", sys.version.split()[0])
        print("Platform:", platform.platform())

        for name, algorithm in self.compressor.algorithms.items():
            try:
                test_data = b"Arithmetic Lab test " * 100

                encoded = algorithm.compress(test_data)
                decoded = algorithm.decompress(encoded)

                passed = decoded == test_data

                print(
                    f"{name}: "
                    f"{'PASS' if passed else 'FAIL'}"
                )

            except Exception as exc:
                print(f"{name}: FAIL ({exc})")

    def test_roundtrip(self, data, algorithm_name):
        encoded = self.compressor.compress(
            data, algorithm_name
        )

        decoded = self.compressor.decompress(encoded)

        return {
            "passed": decoded == data,
            "original_size": len(data),
            "compressed_size": len(encoded),
            "hash_match": FileHandler.verify_integrity(
                data, decoded
            ),
        }

    def benchmark(self, data, algorithm_name, repetitions=3):
        if repetitions < 1:
            raise ValueError("Repetitions must be at least 1.")

        compression_times = []
        decompression_times = []
        memory_peaks = []

        compressed = None

        for _ in range(repetitions):
            tracemalloc.start()

            start = time.perf_counter()
            encoded = self.compressor.compress(
                data, algorithm_name
            )
            compression_time = time.perf_counter() - start

            _, peak_memory = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            start = time.perf_counter()
            decoded = self.compressor.decompress(encoded)
            decompression_time = time.perf_counter() - start

            if decoded != data:
                raise ValueError(
                    f"{algorithm_name} failed integrity verification."
                )

            compression_times.append(compression_time)
            decompression_times.append(decompression_time)
            memory_peaks.append(peak_memory)

            compressed = encoded

        original_size = len(data)
        compressed_size = len(compressed)

        if original_size:
            size_ratio = compressed_size / original_size
            space_saved = (
                1 - size_ratio
            ) * 100
        else:
            size_ratio = 0
            space_saved = 0

        average_compression = statistics.mean(
            compression_times
        )

        average_decompression = statistics.mean(
            decompression_times
        )

        return {
            "algorithm": algorithm_name,
            "original_size": original_size,
            "compressed_size": compressed_size,
            "size_ratio": size_ratio,
            "space_saved_percent": space_saved,
            "compression_time": average_compression,
            "decompression_time": average_decompression,
            "compression_speed_mbps": (
                original_size / average_compression / 1_000_000
                if average_compression > 0 else 0
            ),
            "decompression_speed_mbps": (
                original_size / average_decompression / 1_000_000
                if average_decompression > 0 else 0
            ),
            "peak_memory_bytes": max(memory_peaks),
            "repetitions": repetitions,
            "integrity": True,
        }

    def compare_all(self, data, repetitions=3):
        results = []

        for name in self.compressor.algorithms:
            try:
                result = self.benchmark(
                    data,
                    name,
                    repetitions
                )
                results.append(result)

            except Exception as exc:
                results.append({
                    "algorithm": name,
                    "error": str(exc),
                    "integrity": False,
                })

        return results

    @staticmethod
    def print_results(results):
        print("\n========== BENCHMARK RESULTS ==========\n")

        for result in results:
            print("Algorithm:", result["algorithm"])

            if "error" in result:
                print("Error:", result["error"])
                print()
                continue

            print(
                f"Original size:       "
                f"{result['original_size']:,} bytes"
            )

            print(
                f"Compressed size:     "
                f"{result['compressed_size']:,} bytes"
            )

            print(
                f"Space saved:         "
                f"{result['space_saved_percent']:.2f}%"
            )

            print(
                f"Compression time:    "
                f"{result['compression_time']:.6f} s"
            )

            print(
                f"Decompression time:  "
                f"{result['decompression_time']:.6f} s"
            )

            print(
                f"Compression speed:   "
                f"{result['compression_speed_mbps']:.3f} MB/s"
            )

            print(
                f"Decompression speed: "
                f"{result['decompression_speed_mbps']:.3f} MB/s"
            )

            print(
                f"Peak Python memory:  "
                f"{result['peak_memory_bytes']:,} bytes"
            )

            print(
                "Integrity:",
                "PASS" if result["integrity"] else "FAIL"
            )

            print()
