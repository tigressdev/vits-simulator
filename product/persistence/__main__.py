"""Backups from the command line: python -m product.persistence backup FILE | check"""
import os
import sys

from . import Store

store = Store(os.environ.get("SAVE_DIR", ".cache/port-lune"))
if len(sys.argv) == 3 and sys.argv[1] == "backup":
    store.backup(sys.argv[2])
    print("Copy written.")
elif sys.argv[1:] == ["check"]:
    for s in store.slots():
        if not s.get("empty"):
            rev, w, _ = store.read(s["slot"])
            print(f"Slot {s['slot']}: revision {rev}, day {s['day']}, whole.")
else:
    sys.exit(__doc__)
