"""Check that the committed code works on a clean computer.

It copies the last commit to a temporary folder, installs the packages,
runs the tests and starts the app. Run it with: python scripts/fresh_check.py
"""

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent


def run(step: str, command: list, folder: Path) -> None:
    print(f"\n{step}...", flush=True)
    if subprocess.run([str(part) for part in command], cwd=folder).returncode != 0:
        sys.exit(f"\nFRESH CHECK FAILED at: {step}")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def app_starts(python: Path, folder: Path) -> bool:
    port = free_port()
    app = subprocess.Popen(
        [str(python), "-m", "streamlit", "run", "app.py",
         "--server.headless=true", f"--server.port={port}"],
        cwd=folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(60):
            if app.poll() is not None:
                return False
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/_stcore/health", timeout=2
                ) as reply:
                    if reply.status == 200:
                        return True
            except OSError:
                time.sleep(1)
        return False
    finally:
        app.terminate()
        try:
            app.wait(timeout=10)
        except subprocess.TimeoutExpired:
            app.kill()
            app.wait()


def main() -> None:
    changes = subprocess.run(
        ["git", "status", "--porcelain"], cwd=PROJECT, capture_output=True, text=True
    )
    if changes.returncode != 0:
        sys.exit("This folder is not a Git repository yet. Commit your work first.")
    if changes.stdout.strip():
        sys.exit("Some changes are not committed. Commit them, then run this again.")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        copy = Path(temp) / "copy"
        run("Copying the last commit", ["git", "clone", "--quiet", PROJECT, copy], PROJECT)
        run("Creating a clean environment", [sys.executable, "-m", "venv", ".venv"], copy)
        python = copy / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        run(
            "Installing packages (this can take a few minutes)",
            [python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
             "-r", "requirements.txt"],
            copy,
        )
        run("Running the tests", [python, "-m", "pytest", "-q"], copy)
        print("\nStarting the app...", flush=True)
        if not app_starts(python, copy):
            sys.exit("\nFRESH CHECK FAILED at: Starting the app")
        # Last, so the checks above prove the website works without the MCP package.
        run(
            "Installing the MCP package",
            [python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
             "-r", "requirements-mcp.txt"],
            copy,
        )
        run("Checking the MCP server", [python, "-m", "pytest", "-q", "tests/test_mcp.py"], copy)
    print("\nFRESH CHECK PASSED")


if __name__ == "__main__":
    main()
