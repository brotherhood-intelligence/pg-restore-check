"""Verify a trusted plain SQL backup in disposable PostgreSQL 17."""

import argparse
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path


def docker(*args, **kwargs):
    return subprocess.run(["docker", *args], check=True, **kwargs)


def verify(backup):
    name = f"pg-restore-check-{uuid.uuid4().hex}"
    created = False
    started = False
    restored = False
    cleaned = False
    try:
        docker(
            "create", "--name", name, "--network", "none",
            "--env", "POSTGRES_PASSWORD=" + uuid.uuid4().hex,
            "--env", "POSTGRES_DB=restore_check", "postgres:17",
            stdout=subprocess.DEVNULL,
        )
        created = True
        docker("start", name, stdout=subprocess.DEVNULL)
        started = True
        deadline = time.monotonic() + 60
        while True:
            try:
                docker(
                    "exec", name, "pg_isready", "-h", "127.0.0.1",
                    "-U", "postgres", "-d", "restore_check",
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    timeout=5,
                )
                break
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                if time.monotonic() >= deadline:
                    raise RuntimeError("PostgreSQL did not become ready")
                time.sleep(1)
        with backup.open("rb") as stream:
            docker(
                "exec", "-i", name, "psql", "-X", "-q", "-v", "ON_ERROR_STOP=1",
                "-U", "postgres", "-d", "restore_check", "-f", "-",
                stdin=stream, stdout=subprocess.DEVNULL,
            )
        restored = True
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Check failed: {error}", file=sys.stderr)
    finally:
        if created:
            try:
                docker("rm", "-f", "-v", name, stdout=subprocess.DEVNULL)
                cleaned = True
            except (OSError, subprocess.SubprocessError):
                print(f"Cleanup failed for container {name}", file=sys.stderr)
    restore_result = "passed" if restored else "failed" if started else "not run"
    cleanup_result = "passed" if cleaned else "failed" if created else "not needed"
    print(f"Restore: {restore_result}")
    print(f"Cleanup: {cleanup_result}")
    return 0 if restored and cleaned else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path, help="Local plain SQL backup")
    args = parser.parse_args()
    if not args.backup.is_file() or args.backup.stat().st_size == 0:
        parser.error("provide a nonempty SQL backup file")
    if not shutil.which("docker"):
        parser.error("Docker CLI is required")
    return verify(args.backup)


if __name__ == "__main__":
    sys.exit(main())
