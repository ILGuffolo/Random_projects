
from pathlib import Path


class UserInterface:
    def __init__(self, compressor, filehandler, tester):
        self.compressor = compressor
        self.filehandler = filehandler
        self.tester = tester

    def show_header(self):
        print("\n" + "=" * 45)
        print("       ARITHMETIC COMPRESSION LAB")
        print("=" * 45)

    def show_algorithms(self):
        print("\nAvailable algorithms:")

        for index, info in enumerate(
            self.compressor.list_algorithms(), 1
        ):
            print(f"{index}. {info['name']}")
            print(f"   {info['description']}")

    def choose_algorithm(self):
        algorithms = list(self.compressor.algorithms.keys())

        self.show_algorithms()

        try:
            choice = int(input("\nSelect algorithm: "))

            if not 1 <= choice <= len(algorithms):
                print("Invalid selection.")
                return None

            return algorithms[choice - 1]

        except ValueError:
            print("Please enter a number.")
            return None

    def ask_file(self):
        path = input(
            "\nEnter file path (or drag file into terminal): "
        ).strip().strip('"').strip("'")

        if not path:
            return None

        return Path(path).expanduser()

    def compress_file(self):
        path = self.ask_file()

        if path is None:
            return

        try:
            data = self.filehandler.read_file(path)
            algorithm = self.choose_algorithm()

            if algorithm is None:
                return

            print("\nCompressing...")

            compressed = self.compressor.compress(
                data, algorithm
            )

            output = self.filehandler.save_compressed(
                path, compressed
            )

            print("\nCompression complete!")
            print("Original size:", len(data), "bytes")
            print("Compressed size:", len(compressed), "bytes")
            print("Output:", output)

        except Exception as exc:
            print("Compression failed:", exc)

    def decompress_file(self):
        path = self.ask_file()

        if path is None:
            return

        try:
            compressed = self.filehandler.read_file(path)

            print("\nDecompressing...")

            restored = self.compressor.decompress(compressed)

            original_name = path.name

            if original_name.endswith(".aclab"):
                original_name = original_name[:-6]

            output = self.filehandler.save_decompressed(
                original_name,
                restored
            )

            print("\nDecompression complete!")
            print("Restored size:", len(restored), "bytes")
            print("Output:", output)

        except Exception as exc:
            print("Decompression failed:", exc)

    def benchmark_file(self):
        path = self.ask_file()

        if path is None:
            return

        try:
            data = self.filehandler.read_file(path)

            print("\n1. Test one algorithm")
            print("2. Compare all algorithms")

            choice = input("\nChoice: ").strip()

            if choice == "1":
                algorithm = self.choose_algorithm()

                if algorithm is None:
                    return

                repetitions = self.ask_repetitions()

                result = self.tester.benchmark(
                    data, algorithm, repetitions
                )

                self.tester.print_results([result])

            elif choice == "2":
                repetitions = self.ask_repetitions()

                results = self.tester.compare_all(
                    data, repetitions
                )

                self.tester.print_results(results)

            else:
                print("Invalid choice.")

        except Exception as exc:
            print("Benchmark failed:", exc)

    @staticmethod
    def ask_repetitions():
        try:
            value = int(
                input("Number of repetitions (default 3): ") or "3"
            )

            if value < 1 or value > 100:
                raise ValueError

            return value

        except ValueError:
            print("Invalid value. Using 3 repetitions.")
            return 3

    def show_main_menu(self):
        print("\n1. Compress file")
        print("2. Decompress file")
        print("3. Benchmark algorithms")
        print("4. List algorithms")
        print("5. Run environment tests")
        print("0. Exit")

    def run(self):
        self.show_header()

        while True:
            self.show_main_menu()

            choice = input("\nSelect an option: ").strip()

            if choice == "1":
                self.compress_file()

            elif choice == "2":
                self.decompress_file()

            elif choice == "3":
                self.benchmark_file()

            elif choice == "4":
                self.show_algorithms()

            elif choice == "5":
                self.tester.test_environment()

            elif choice == "0":
                print("\nExiting Arithmetic Lab.")
                break

            else:
                print("\nInvalid option.")

