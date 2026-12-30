from datetime import datetime, timezone
import json
from pathlib import Path
import socket
import sys
import paramiko

REQUIRED_KEYS = ("name", "host", "username", "command")


def validate_name(name: object) -> str:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Each target needs a non-empty 'name'.")
    if "/" in name or "\\" in name or ".." in name:
        raise ValueError(f"Unsafe target name: {name!r}")
    return name.strip()


def load_targets(inventory_path: Path) -> list[dict]:
    data = json.loads(inventory_path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Target list must be a JSON list.")

    cleaned: list[dict] = []
    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Entry #{index} must be an object.")
        missing = [key for key in REQUIRED_KEYS if not item.get(key)]
        if missing:
            raise ValueError(f"Entry #{index} is missing: {', '.join(missing)}")
        item = dict(item)
        item["name"] = validate_name(item["name"])
        cleaned.append(item)
    return cleaned


def load_known_hosts(client: paramiko.SSHClient) -> None:
    client.load_system_host_keys()
    user_known_hosts = Path.home() / ".ssh" / "known_hosts"
    if user_known_hosts.is_file():
        client.load_host_keys(str(user_known_hosts))


def snapshot_host(target: dict, out_dir: Path, timeout: float = 10.0) -> Path:
    client = paramiko.SSHClient()
    load_known_hosts(client)
    client.set_missing_host_key_policy(paramiko.RejectPolicy())

    try:
        client.connect(
            hostname=target["host"],
            port=int(target.get("port", 22)),
            username=target["username"],
            key_filename=target.get("key_path"),
            timeout=timeout,
            allow_agent=False,
            look_for_keys=False,
        )
        _, stdout, stderr = client.exec_command(target["command"], timeout=timeout)
        exit_code = stdout.channel.recv_exit_status()
        output = stdout.read().decode("utf-8", errors="replace")
        err_text = stderr.read().decode("utf-8", errors="replace").strip()
        if exit_code != 0:
            raise RuntimeError(f"exit {exit_code}: {err_text or 'no error text'}")
    finally:
        client.close()

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = out_dir / f"{target['name']}_{stamp}.txt"
    dest.write_text(output, encoding="utf-8")
    return dest


def main() -> int:
    inventory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("targets.example.json")
    out_dir = Path("backups")
    out_dir.mkdir(exist_ok=True)
    failures = 0

    try:
        targets = load_targets(inventory)
    except (OSError, ValueError) as exc:
        print(f"[FAIL] Could not read {inventory}: {exc}")
        return 1

    for target in targets:
        try:
            saved = snapshot_host(target, out_dir)
            print(f"[OK]   {target['name']} -> {saved}")
        except (paramiko.SSHException, socket.timeout, OSError, RuntimeError, KeyError, ValueError) as exc:
            print(f"[FAIL] {target.get('name', 'unknown')}: {exc}")
            failures += 1

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
