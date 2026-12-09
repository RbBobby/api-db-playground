"""Start Uvicorn on an OS-assigned loopback port and report it to the runner."""
import socket
import sys
from pathlib import Path

import uvicorn


def main(port_file: Path):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        temp_file = port_file.with_suffix(".tmp")
        temp_file.write_text(str(port))
        temp_file.replace(port_file)

        config = uvicorn.Config("app.main:app", host="127.0.0.1", port=port, log_level="warning")
        uvicorn.Server(config).run(sockets=[listener])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
