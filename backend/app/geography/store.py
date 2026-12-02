import hashlib
import json
import re
import sqlite3
import unicodedata
from collections import Counter
from contextlib import closing
from pathlib import Path
from threading import Lock


def search_key(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


class GeographyStore:
    def __init__(self, path: Path, seed: Path | None = None):
        self.path = path
        self.seed = seed
        self.lock = Lock()
        self.initialized = False

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self):
        with self.lock:
            if self.initialized:
                return
            with closing(self.connect()) as db:
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if version > 1:
                    raise sqlite3.DatabaseError("Unsupported geography database schema.")
                if version == 0:
                    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
                    db.executescript("BEGIN;\n" + schema + "\nPRAGMA user_version = 1;\nCOMMIT;")
                empty = db.execute("SELECT 1 FROM geography_versions LIMIT 1").fetchone() is None
            if empty and self.seed:
                self._import(self.seed)
            self.initialized = True

    def import_snapshot(self, path: Path):
        self.initialize()
        return self._import(path)

    def _import(self, path: Path):
        payload = path.read_bytes()
        digest = hashlib.sha256(payload).hexdigest()
        data = json.loads(payload)
        version = data["version"]
        nodes = {}
        kinds = {"country", "state", "union_territory", "district", "historic_district", "town", "urban_body"}
        for node in data["locations"]:
            identifier, name, kind, *_ = node
            if identifier in nodes or not re.fullmatch(r"[a-z0-9-]{1,80}", identifier) or not name.strip() or kind not in kinds:
                raise ValueError(f"Duplicate or invalid location: {identifier}")
            nodes[identifier] = kind
        parents = {
            "administrative": {("state", "country"), ("union_territory", "country"), ("district", "state"),
                               ("district", "union_territory"), ("urban_body", "state"), ("urban_body", "union_territory")},
            "census_2011": {("town", "historic_district")},
            "official_crosswalk": {("historic_district", "district")},
            "official_coverage": {("urban_body", "district")},
        }
        memberships = Counter()
        for child, parent, relation in data["relationships"]:
            if (nodes.get(child), nodes.get(parent)) not in parents.get(relation, set()):
                raise ValueError(f"Invalid geography relationship: {child}, {parent}, {relation}")
            memberships[child, relation] += 1
        for identifier, kind in nodes.items():
            if kind in {"state", "union_territory", "district", "urban_body"} and memberships[identifier, "administrative"] != 1:
                raise ValueError(f"Expected one administrative parent for {identifier}.")
            if kind == "town" and not memberships[identifier, "census_2011"]:
                raise ValueError(f"Missing Census district membership for {identifier}.")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT checksum FROM geography_versions WHERE id = ?", (version,)).fetchone()
            if prior:
                if prior["checksum"] != digest:
                    raise ValueError("Snapshot version already exists with different contents.")
                return False
            db.execute("INSERT INTO geography_versions VALUES (?, ?, ?)", (version, digest, json.dumps(data["metadata"])))
            db.executemany("INSERT INTO dataset_sources VALUES (?, ?, ?, ?, ?)", ((version, *row) for row in data["sources"]))
            db.executemany("INSERT INTO locations VALUES (?, ?, ?, ?, ?, ?)", ((version, *row) for row in data["locations"]))
            db.executemany("INSERT INTO administrative_relationships VALUES (?, ?, ?, ?)",
                           ((version, *row) for row in data["relationships"]))
            aliases = {(identifier, name) for identifier, name, *_ in data["locations"]}
            aliases.update(map(tuple, data.get("aliases", [])))
            if any(not search_key(alias) for _, alias in aliases):
                raise ValueError("Blank location alias.")
            db.executemany("INSERT INTO location_aliases VALUES (?, ?, ?, ?)",
                           ((version, identifier, alias, search_key(alias)) for identifier, alias in sorted(aliases)))
            db.executemany("INSERT INTO geographical_coordinates VALUES (?, ?, ?, ?)",
                           ((version, *row) for row in data.get("coordinates", [])))
        return True

    @staticmethod
    def snapshot(db, version=None):
        if version is None:
            return db.execute("SELECT * FROM geography_versions ORDER BY rowid DESC LIMIT 1").fetchone()
        return db.execute("SELECT * FROM geography_versions WHERE id = ?", (version,)).fetchone()
