CREATE TABLE IF NOT EXISTS geography_versions (
    id TEXT PRIMARY KEY,
    checksum TEXT NOT NULL UNIQUE,
    metadata TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dataset_sources (
    version TEXT NOT NULL REFERENCES geography_versions(id),
    id TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    observed_on TEXT NOT NULL,
    PRIMARY KEY (version, id)
);
CREATE TABLE IF NOT EXISTS locations (
    version TEXT NOT NULL REFERENCES geography_versions(id),
    id TEXT NOT NULL,
    name TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('country','state','union_territory','district','historic_district','town','urban_body')),
    source TEXT NOT NULL,
    official_code TEXT,
    PRIMARY KEY (version, id),
    FOREIGN KEY (version, source) REFERENCES dataset_sources(version, id)
);
CREATE TABLE IF NOT EXISTS administrative_relationships (
    version TEXT NOT NULL,
    child TEXT NOT NULL,
    parent TEXT NOT NULL,
    relation TEXT NOT NULL,
    PRIMARY KEY (version, child, parent, relation),
    FOREIGN KEY (version, child) REFERENCES locations(version, id),
    FOREIGN KEY (version, parent) REFERENCES locations(version, id)
);
CREATE TABLE IF NOT EXISTS location_aliases (
    version TEXT NOT NULL,
    location TEXT NOT NULL,
    alias TEXT NOT NULL,
    search_key TEXT NOT NULL COLLATE NOCASE,
    PRIMARY KEY (version, location, alias),
    FOREIGN KEY (version, location) REFERENCES locations(version, id)
);
CREATE TABLE IF NOT EXISTS geographical_coordinates (
    version TEXT NOT NULL,
    location TEXT NOT NULL,
    latitude REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    PRIMARY KEY (version, location),
    FOREIGN KEY (version, location) REFERENCES locations(version, id)
);
CREATE INDEX IF NOT EXISTS geo_parent ON administrative_relationships(version, parent, relation, child);
CREATE INDEX IF NOT EXISTS geo_lookup ON location_aliases(version, search_key, location);
CREATE INDEX IF NOT EXISTS geo_kind ON locations(version, kind, name, id);
CREATE VIEW IF NOT EXISTS states_and_territories AS SELECT * FROM locations WHERE kind IN ('state','union_territory');
CREATE VIEW IF NOT EXISTS districts AS SELECT * FROM locations WHERE kind IN ('district','historic_district');
CREATE VIEW IF NOT EXISTS cities_and_towns AS SELECT * FROM locations WHERE kind IN ('town','urban_body');
