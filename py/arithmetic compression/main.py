
from compressor import CompressorManager
from filehandler import FileHandler
from tester import Tester
from UI import UserInterface


def main():
    print("Initializing Arithmetic Compression Lab...")

    try:
        # Initialize core components
        compressor = CompressorManager()

        filehandler = FileHandler()

        tester = Tester(compressor)

        # Initialize user interface
        ui = UserInterface(
            compressor=compressor,
            filehandler=filehandler,
            tester=tester
        )

        print(
            f"Loaded {len(compressor.algorithms)} compression algorithms."
        )

        # Start application
        ui.run()

    except KeyboardInterrupt:
        print("\nApplication interrupted.")

    except Exception as exc:
        print(f"\nFatal application error: {exc}")


if __name__ == "__main__":
    main()
