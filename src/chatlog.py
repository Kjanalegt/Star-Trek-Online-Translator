"""Incremental, bounded reader for Star Trek Online ChatLog records."""

from pathlib import Path
import re, os, time

HEADER = re.compile(r"^\[([^\]]+)\](.*)$")
CHANNELS = {"npc": "NPC", "mission": "Mission"}
LIMIT = 1024 * 1024


def parse(text):
    rows = []
    active = None
    for line in text.lstrip("\ufeff").splitlines():
        match = HEADER.match(line)
        if match and "," in match[1]:
            fields = match[1].split(",")
            kind = CHANNELS.get(fields[-1].strip().lower())
            active = None
            if kind and len(fields) >= 5:
                active = [kind, fields[3].strip().rstrip("@"), match[2]]
                rows.append(active)
        elif active is not None:
            active[2] += "\n" + line
    return [(kind, name, msg.strip()) for kind, name, msg in rows if msg.strip()]


def latest(path):
    if not path.strip():
        return None
    p = Path(path.strip().strip('"'))
    if p.is_file():
        return p
    if not p.is_dir():
        return None
    choices = []
    for f in p.iterdir():
        if f.name.lower().startswith("chat") and f.suffix.lower() == ".log":
            try:
                if f.is_file():
                    choices.append((f.stat().st_mtime_ns, f.name, f))
            except FileNotFoundError:
                continue
    return max(choices)[2] if choices else None


def recent(p):
    with p.open("rb") as f:
        offset = max(0, os.fstat(f.fileno()).st_size - 4 * LIMIT)
        f.seek(offset)
        if offset:
            f.readline(LIMIT)
        return parse(f.read(4 * LIMIT).decode("utf-8-sig", "replace"))


class Tail:
    def __init__(self, path, clock=time.monotonic):
        self.path = path
        self.clock = clock
        self.file = latest(path)
        if not self.file:
            raise FileNotFoundError(
                "Choisissez un fichier chat*.log ou son dossier GameClient."
            )
        stat = self.file.stat()
        self.identity = (stat.st_dev, stat.st_ino)
        self.pos = stat.st_size
        self.pending = b""
        self.last = 0
        self.stamp = stat.st_mtime_ns
        with self.file.open("rb") as f:
            f.seek(max(0, self.pos - 64))
            self.anchor = f.read(min(64, self.pos))

    def read(self):
        p = latest(self.path)
        if not p:
            raise FileNotFoundError("En attente du journal STO…")
        now = self.clock()
        previous = []
        with p.open("rb") as f:
            stat = os.fstat(f.fileno())
            ident = (stat.st_dev, stat.st_ino)
            if p != self.file and stat.st_mtime_ns < self.stamp:
                return []
            f.seek(max(0, self.pos - len(self.anchor)))
            changed = f.read(len(self.anchor)) != self.anchor
            if (
                p != self.file
                or ident != self.identity
                or stat.st_size < self.pos
                or changed
            ):
                end = self.pending.rfind(b"\n") + 1
                previous = parse(self.pending[:end].decode("utf-8-sig", "replace"))
                self.anchor = b""
                self.pos = 0
                self.pending = b""
                self.file = p
                self.identity = ident
            self.stamp = stat.st_mtime_ns
            f.seek(self.pos)
            data = f.read(65536)
            self.pos = f.tell()
            self.anchor = (self.anchor + data)[-64:]
        if data:
            self.pending += data
            self.last = now
        if len(self.pending) > LIMIT:
            self.pending = b""
            raise OSError("Entrée de journal trop longue, ignorée.")
        # Commit completed records even under constant chat activity.
        # Keep the last record for possible continuation lines.
        end = self.pending.rfind(b"\n") + 1
        if not end:
            return previous
        if now - self.last < 0.30 or end < len(self.pending):
            last = self.pending.rfind(b"\n[", 0, end + 1)
            if last < 0:
                return previous
            end = last + 1
        ready, self.pending = self.pending[:end], self.pending[end:]
        return previous + parse(ready.decode("utf-8-sig", "replace"))
