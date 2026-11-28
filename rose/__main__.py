"""Bootstrap command for Project ROSE."""

import argparse
from collections.abc import Sequence

from rose import __version__


def main(argv: Sequence[str] | None = None) -> int:
    """Run the bootstrap command without starting an unfinished UI."""
    parser = argparse.ArgumentParser(
        prog="rose",
        description="Project ROSE desktop assistant bootstrap.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.parse_args(argv)

    print("ROSE foundation is installed. The desktop HUD is not implemented yet.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
