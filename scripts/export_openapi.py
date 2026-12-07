"""Export the generated OpenAPI document from the project root."""

import json
from pathlib import Path

from ticket_api.main import app


def main() -> None:
    output_path = Path(__file__).resolve().parents[1] / "specs" / "openapi.json"
    output_path.write_text(
        json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Exported OpenAPI document to {output_path}")


if __name__ == "__main__":
    main()
