#!/usr/bin/env python3
"""Run one Molecule scenario isolated from other runs on the same Docker host.

Use it through `make molecule` and `make molecule-destroy`; see DEVELOPMENT.md.
"""

import argparse
import fcntl
import os
import re
import sys
from pathlib import Path

CHECKOUT = Path(__file__).resolve().parents[2]
EXTENSIONS = CHECKOUT / "extensions"

# Starts with a letter because role-machine-strategy-free has an `instance-1`
RUN_NAME = re.compile(r"[a-z]([a-z0-9-]{0,38}[a-z0-9])?")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    # Not `reset`, which removes every Molecule container on the machine
    parser.add_argument("command", choices=("test", "converge", "verify", "destroy"))
    parser.add_argument("scenario", help="scenario name, such as role-machine-default")
    parser.add_argument("run", help="name for this run, added to its container and network names")
    args = parser.parse_args()

    if not RUN_NAME.fullmatch(args.run):
        sys.exit(
            f"Invalid run name '{args.run}': use up to 40 lowercase letters, digits and hyphens, "
            "starting with a letter and not ending with a hyphen."
        )
    if not (EXTENSIONS / "molecule" / args.scenario / "molecule.yml").is_file():
        sys.exit(f"No scenario named '{args.scenario}' in {EXTENSIONS / 'molecule'}.")

    # Shared by every checkout on this machine
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    home = cache / "artis3n-tailscale-molecule" / args.run
    namespace = home / "collections" / "ansible_collections" / "artis3n"
    namespace.mkdir(parents=True, exist_ok=True)

    lock = os.open(home / ".lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(f"Run '{args.run}' is already in progress; choose another name.")
    # Molecule holds the lock until it exits
    os.set_inheritable(lock, True)

    # Makes artis3n.tailscale resolve to this checkout
    link = namespace / "tailscale"
    link.unlink(missing_ok=True)
    link.symlink_to(CHECKOUT)

    os.environ.update(
        MOLECULE_SUFFIX=f"-{args.run}",
        ANSIBLE_HOME=str(home),
        ANSIBLE_COLLECTIONS_PATH=str(home / "collections"),
    )
    # These would point Molecule at another run's temp directory or checkout
    for name in ("MOLECULE_EPHEMERAL_DIRECTORY", "MOLECULE_PROJECT_DIRECTORY"):
        os.environ.pop(name, None)
    os.chdir(EXTENSIONS)
    os.execvp("molecule", ["molecule", args.command, "--scenario-name", args.scenario])


if __name__ == "__main__":
    main()
