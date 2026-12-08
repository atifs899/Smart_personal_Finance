CREATE TABLE IF NOT EXISTS users (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
  email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user')),
  created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER NOT NULL REFERENCES users(id),
  name       TEXT NOT NULL COLLATE NOCASE,
  kind       TEXT NOT NULL CHECK (kind IN ('INCOME','EXPENSE')),
  created_at TEXT NOT NULL,
  UNIQUE (user_id, name),
  UNIQUE (id, user_id)                      -- parent key for composite FKs
);

CREATE TABLE IF NOT EXISTS transactions (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id      INTEGER NOT NULL REFERENCES users(id),
  category_id  INTEGER NOT NULL,
  type         TEXT NOT NULL CHECK (type IN ('INCOME','EXPENSE')),
  amount_minor INTEGER NOT NULL CHECK (amount_minor > 0),
  txn_date     TEXT NOT NULL,
  description  TEXT CHECK (description IS NULL OR length(description) <= 200),
  created_at   TEXT NOT NULL,
  updated_at   TEXT NOT NULL,
  FOREIGN KEY (category_id, user_id) REFERENCES categories (id, user_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_txn_user_date     ON transactions (user_id, txn_date);
CREATE INDEX IF NOT EXISTS idx_txn_user_category ON transactions (user_id, category_id);

CREATE TABLE IF NOT EXISTS budgets (
  id                   INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id              INTEGER NOT NULL REFERENCES users(id),
  period_type          TEXT NOT NULL CHECK (period_type IN ('WEEKLY','MONTHLY')),
  period_start         TEXT NOT NULL,        -- Monday (weekly) or day 1 (monthly)
  category_id          INTEGER,              -- NULL = overall budget
  allocated_minor      INTEGER NOT NULL CHECK (allocated_minor > 0),
  savings_target_minor INTEGER CHECK (savings_target_minor IS NULL OR savings_target_minor >= 0),
  created_at           TEXT NOT NULL,
  updated_at           TEXT NOT NULL,
  FOREIGN KEY (category_id, user_id) REFERENCES categories (id, user_id) ON DELETE RESTRICT,
  CHECK (savings_target_minor IS NULL OR category_id IS NULL)   -- target only on overall budgets
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_budget_scope
  ON budgets (user_id, period_type, period_start, COALESCE(category_id, 0));
