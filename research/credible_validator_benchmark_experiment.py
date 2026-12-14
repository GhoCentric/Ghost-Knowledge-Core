from __future__ import annotations

import json

from research.credible_validator_benchmark import build_result


def main() -> None:
    print(json.dumps(build_result(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
