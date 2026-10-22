"""Start the ScamShield server on http://localhost:8000 and open the browser."""
from __future__ import annotations

import os
import threading
import webbrowser

import uvicorn


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    if os.environ.get("SCAMSHIELD_NO_BROWSER") != "1":
        threading.Timer(4.0, lambda: webbrowser.open(f"http://localhost:{port}")).start()
    uvicorn.run("scamshield.api.app:app", host="0.0.0.0", port=port, log_level="info")


if __name__ == "__main__":
    main()
