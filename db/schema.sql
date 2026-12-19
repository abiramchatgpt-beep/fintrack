CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    email       TEXT    NOT NULL UNIQUE,
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id               INTEGER NOT NULL REFERENCES users(user_id),
    account_name          TEXT    NOT NULL,
    account_type          TEXT    NOT NULL CHECK (account_type IN ('savings', 'current', 'credit_card', 'cash')),
    opening_balance_paise INTEGER NOT NULL DEFAULT 0,
    created_at            TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    parent_id   INTEGER REFERENCES categories(category_id),
    kind        TEXT    NOT NULL CHECK (kind IN ('income', 'expense')),
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS merchants (
    merchant_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    clean_name          TEXT    NOT NULL UNIQUE,
    default_category_id INTEGER REFERENCES categories(category_id),
    created_at          TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS import_batches (
    batch_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(user_id),
    source_file TEXT    NOT NULL,
    imported_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    row_count   INTEGER NOT NULL DEFAULT 0 CHECK (row_count >= 0)
);

CREATE TABLE IF NOT EXISTS transactions (
    txn_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id      INTEGER NOT NULL REFERENCES accounts(account_id),
    category_id     INTEGER REFERENCES categories(category_id),
    merchant_id     INTEGER REFERENCES merchants(merchant_id),
    batch_id        INTEGER REFERENCES import_batches(batch_id),
    ref_no          TEXT    NOT NULL,
    txn_date        TEXT    NOT NULL,
    amount_paise    INTEGER NOT NULL CHECK (amount_paise > 0),
    txn_type        TEXT    NOT NULL CHECK (txn_type IN ('debit', 'credit')),
    raw_description TEXT    NOT NULL,
    payment_mode    TEXT,
    user_corrected  INTEGER NOT NULL DEFAULT 0 CHECK (user_corrected IN (0, 1)),
    anomaly_score   REAL,
    is_anomaly      INTEGER NOT NULL DEFAULT 0 CHECK (is_anomaly IN (0, 1)),
    created_at      TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (account_id, ref_no)
);

CREATE TABLE IF NOT EXISTS budgets (
    budget_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(user_id),
    category_id INTEGER NOT NULL REFERENCES categories(category_id),
    month       TEXT    NOT NULL,
    limit_paise INTEGER NOT NULL CHECK (limit_paise > 0),
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, category_id, month)
);

CREATE TABLE IF NOT EXISTS ml_predictions (
    pred_id               INTEGER PRIMARY KEY AUTOINCREMENT,
    txn_id                INTEGER NOT NULL REFERENCES transactions(txn_id),
    model_version         TEXT    NOT NULL,
    predicted_category_id INTEGER NOT NULL REFERENCES categories(category_id),
    confidence            REAL    NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    predicted_at          TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);