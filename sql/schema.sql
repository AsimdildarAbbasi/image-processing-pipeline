-- Create our database
CREATE DATABASE imagepipeline;

-- Connect to it (in psql: \c imagepipeline)
-- In pgAdmin: right-click imagepipeline → Query Tool

-- Create the metadata table
CREATE TABLE image_metadata (
    id                    UUID PRIMARY KEY,
    filename              TEXT NOT NULL,
    original_size_bytes   INTEGER,
    compressed_size_bytes INTEGER,
    width                 INTEGER,
    height                INTEGER,
    output_key            TEXT,
    thumbnail_key         TEXT,
    processed_at          TIMESTAMP
);

-- Verify it was created:
SELECT * FROM image_metadata;
-- Should show: (0 rows) — table exists but empty
