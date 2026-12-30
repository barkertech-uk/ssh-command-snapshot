# SSH Command Snapshot Utility

A lightweight Python CLI utility built with Paramiko to execute read-only diagnostic or configuration commands across OpenSSH hosts using key-based authentication and save UTC-timestamped output snapshots.

## Scope & Caveats

* **OpenSSH Hosts Only:** Designed for standard OpenSSH servers (Linux and Windows OpenSSH). Interactive network device shells (such as Cisco IOS, NX-OS, or Juniper Junos) require a stateful terminal library like Netmiko or Scrapli to handle pagination and vendor prompts.
* **Trusted Inventory Input:** The script executes the exact `command` string defined in your local JSON inventory file. Only run inventory files you authored and control.
* **Strict Host-Key Verification:** Uses `paramiko.RejectPolicy()` and loads system/user `known_hosts` rather than auto-trusting unknown host keys.

## Features

* **Key-Only Authentication:** Uses explicit SSH private keys (`allow_agent=False`, `look_for_keys=False`) with zero hardcoded credentials.
* **Input & Path Validation:** Validates required JSON fields (`name`, `host`, `username`, `command`) and blocks path traversal characters (`/`, `\`, `..`) in target names before connecting.
* **UTC-Timestamped Snapshots:** Writes command output to `backups/<name>_<YYYYMMDDTHHMMSSZ>.txt`.
* **Graceful Error Handling:** Catches SSH, socket, timeout, and non-zero exit code errors per host so one unreachable target does not halt the remaining batch.

## Requirements

* Python 3.9 or newer
* `paramiko==5.1.0` (listed in `requirements.txt`)

## Installation & Setup

1. Clone the repository and enter the directory:
   ```bash
   git clone https://github.com/barkertech-uk/ssh-command-snapshot.git
   cd ssh-command-snapshot
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\python -m pip install -r requirements.txt
   # Linux/macOS:
   .venv/bin/pip install -r requirements.txt
   ```

3. Add your target host's SSH public key to `~/.ssh/known_hosts` (required by `RejectPolicy()`):
   ```bash
   ssh-keyscan -p 2222 127.0.0.1 >> ~/.ssh/known_hosts
   ```

4. Copy `targets.example.json` to `targets.json` (ignored by Git) and update the host, port, username, and key path:
   ```bash
   cp targets.example.json targets.json
   python snapshot_hosts.py targets.json
   ```

## Example Output

```text
$ python snapshot_hosts.py targets.json
[OK]   local-lab-host -> backups/local-lab-host_20261229T231219Z.txt

$ python snapshot_hosts.py targets.example.json
[FAIL] local-ubuntu-lab: [Errno None] Unable to connect to port 2222 on 127.0.0.1
```

## License

MIT License — see `LICENSE` for details.
