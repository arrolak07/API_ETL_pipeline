CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    title_length INTEGER,
    body_word_count INTEGER,
    extracted_at TIMESTAMPTZ
);