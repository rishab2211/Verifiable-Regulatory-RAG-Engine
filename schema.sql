CREATE EXTENSION IF NOT EXISTS vector;

-- One row per PDF.
CREATE TABLE documents (
    id         text PRIMARY KEY,
    title      text NOT NULL,
    source_url text NOT NULL,
    issued_on  date NOT NULL,
    status     text NOT NULL CHECK (status IN ('current', 'withdrawn')),
    file_name  text NOT NULL
);

-- Full text of each page. The citation check searches this, not the chunks.
CREATE TABLE pages (
    document_id text NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    page        int  NOT NULL,
    content     text NOT NULL,
    PRIMARY KEY (document_id, page)
);

-- The searchable pieces.
CREATE TABLE chunks (
    id           serial PRIMARY KEY,
    document_id  text NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    page_start   int  NOT NULL,
    page_end     int  NOT NULL CHECK (page_end >= page_start),
    section_path text NOT NULL,
    content      text NOT NULL,
    token_count  int  NOT NULL,
    embedding    vector(384) NOT NULL,
    -- Postgres fills this in itself, so it can never be out of step with content.
    tsv tsvector GENERATED ALWAYS AS
        (to_tsvector('english', section_path || ' ' || content)) STORED
);

CREATE INDEX chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX chunks_tsv_idx ON chunks USING gin (tsv);
CREATE INDEX chunks_document_idx ON chunks (document_id);


-- Naive 500-token chunks, only for the chunking experiment.
CREATE TABLE chunks_fixed (LIKE chunks INCLUDING ALL);