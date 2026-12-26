CREATE TABLE IF NOT EXISTS phases (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    position INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS concepts (
    id INTEGER PRIMARY KEY CHECK (id BETWEEN 0 AND 9007199254740991),
    phase_id INTEGER NOT NULL REFERENCES phases,
    position INTEGER NOT NULL,
    title TEXT UNIQUE NOT NULL,
    prerequisite INTEGER REFERENCES concepts DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE IF NOT EXISTS lessons (
    concept_id INTEGER PRIMARY KEY REFERENCES concepts,
    body TEXT NOT NULL,
    cost TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS exercises (
    concept_id INTEGER REFERENCES concepts,
    step INTEGER CHECK (step BETWEEN 0 AND 4),
    prompt TEXT NOT NULL,
    details TEXT NOT NULL,
    PRIMARY KEY (concept_id, step)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS checkpoints (
    concept_id INTEGER REFERENCES concepts,
    position INTEGER,
    code TEXT NOT NULL,
    answer TEXT NOT NULL,
    PRIMARY KEY (concept_id, position)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS solutions (
    concept_id INTEGER,
    step INTEGER CHECK (step IN (2, 4)),
    code TEXT NOT NULL,
    frames TEXT NOT NULL,
    PRIMARY KEY (concept_id, step),
    FOREIGN KEY (concept_id, step) REFERENCES exercises ON DELETE CASCADE
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS test_cases (
    concept_id INTEGER,
    step INTEGER,
    position INTEGER,
    input TEXT NOT NULL,
    expected TEXT NOT NULL,
    call TEXT NOT NULL,
    PRIMARY KEY (concept_id, step, position),
    FOREIGN KEY (concept_id, step) REFERENCES solutions ON DELETE CASCADE
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS examples (
    concept_id INTEGER,
    step INTEGER,
    position INTEGER,
    note TEXT NOT NULL,
    PRIMARY KEY (concept_id, step, position),
    FOREIGN KEY (concept_id, step, position) REFERENCES test_cases ON DELETE CASCADE
) WITHOUT ROWID;
