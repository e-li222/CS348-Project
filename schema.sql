DROP TABLE IF EXISTS Build;
DROP TABLE IF EXISTS Branch;
DROP TABLE IF EXISTS Repository;

CREATE TABLE Repository (
    repo_id INTEGER PRIMARY KEY, 
    repo_name TEXT NOT NULL UNIQUE
);

CREATE TABLE Branch (
    branch_id INTEGER PRIMARY KEY, 
    repo_id INTEGER NOT NULL, 
    branch_name TEXT NOT NULL, 
    UNIQUE(repo_id, branch_name),
    FOREIGN KEY (repo_id) REFERENCES Repository(repo_id)
        ON DELETE RESTRICT
);

CREATE TABLE Build (
    build_id INTEGER PRIMARY KEY,
    curr_status TEXT NOT NULL CHECK(curr_status in ('running', 'success', 'failed', 'cancelled')), 
    started_at TEXT NOT NULL, 
    duration_in_sec INTEGER NOT NULL CHECK(duration_in_sec >= 0), 
    commit_id TEXT NOT NULL,
    branch_id INTEGER NOT NULL, 
    FOREIGN KEY (branch_id) REFERENCES Branch(branch_id)
        ON DELETE CASCADE

);

CREATE INDEX idx_build_branch_started ON Build(branch_id, started_at);
CREATE INDEX idx_build_started ON Build(started_at);
CREATE INDEX idx_branch_name ON Branch(branch_name);


INSERT INTO Repository (repo_name) VALUES 
    ('emily-app'),
    ('fun-game'),
    ('testing');

INSERT INTO Branch (repo_id, branch_name) VALUES 
    (1, 'first-branch'), (1, 'oops'),
    (2, 'my-feature'), (2, 'new-implementation'),
    (3, 'testingtesting');

INSERT INTO Build (curr_status, started_at, duration_in_sec, commit_id, branch_id) VALUES
    ('success',   '2026-10-21 09:14:00', 312, 'a3f9c1e', 1),
    ('success',   '2026-10-22 13:40:00', 298, 'b71d02a', 1),
    ('failed',    '2026-10-23 16:05:00', 145, 'c0e4f88', 2),
    ('failed',    '2026-10-24 10:22:00', 160, 'd92ab31', 2),
    ('failed',    '2026-10-27 11:48:00', 171, 'e5c7d90', 2),
    ('success',   '2026-10-28 15:30:00', 305, 'f1a2b3c', 2),
    ('success',   '2026-10-29 08:55:00', 420, '0b9e7d4', 3),
    ('cancelled', '2026-10-30 17:12:00',  60, '1c4f8a2', 3),
    ('success',   '2026-11-02 12:01:00', 398, '2d5e9b6', 4),
    ('failed',    '2026-11-04 14:37:00', 210, '3e6fac7', 4),
    ('success',   '2026-11-06 09:20:00', 410, '4f70bd8', 4),
    ('success',   '2026-11-08 18:45:00',  95, '5a81ce9', 5),
    ('running',   '2026-11-11 18:30:00',   0, '6b92dfa', 5);