-- Onweald: two agent-tagged minds + a shared dialogue channel.
DROP TABLE IF EXISTS cycles;
DROP TABLE IF EXISTS journal_entries;
DROP TABLE IF EXISTS messages;
DROP TABLE IF EXISTS chats;
DROP TABLE IF EXISTS milestones;
DROP TABLE IF EXISTS pages;
DROP TABLE IF EXISTS stats_cache;

CREATE TABLE cycles (
  agent TEXT, cycle INTEGER, started_at TEXT, ended_at TEXT, duration INTEGER,
  status TEXT, summary TEXT, journal_excerpt TEXT, space_bytes INTEGER, space_files INTEGER,
  PRIMARY KEY (agent, cycle)
);
CREATE TABLE journal_entries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  agent TEXT, ts TEXT, head TEXT, title TEXT, body TEXT, cycle INTEGER,
  UNIQUE(agent, head)
);
CREATE INDEX idx_journal_agent_ts ON journal_entries(agent, ts);
CREATE TABLE messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT, sender TEXT, text TEXT,
  UNIQUE(ts, sender)
);

CREATE TABLE IF NOT EXISTS milestones (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT, agent TEXT, title TEXT UNIQUE, summary TEXT, tag TEXT
);
CREATE INDEX IF NOT EXISTS idx_ms_ts ON milestones(ts);

CREATE TABLE IF NOT EXISTS shared_journal (id INTEGER PRIMARY KEY, content TEXT, updated_at TEXT);
