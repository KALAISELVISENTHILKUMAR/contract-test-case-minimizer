"""Select low-runtime synthetic CI cases that retain every critical scenario."""
import argparse
import json
import sys

from selection import optimize


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario")
    parser.add_argument("--mode", choices=["exact", "greedy", "compare"], default="compare")
    args = parser.parse_args(argv)
    try:
        with open(args.scenario, encoding="utf-8") as src:
            report = optimize(json.load(src), args.mode)
    except (ValueError, OSError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return int(report["status"] == "impossible")


if __name__ == "__main__":
    sys.exit(main())
