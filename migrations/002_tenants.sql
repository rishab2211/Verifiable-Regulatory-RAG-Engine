-- Tenants: each customer organisation sees only its own documents.

CREATE TABLE tenants (
    id   text PRIMARY KEY,
    name text NOT NULL
);
INSERT INTO tenants (id, name) VALUES ('demo', 'Demo tenant'), ('acme', 'Acme Finance');

-- 1. A tenant_id on every table that holds customer data.
--    Existing rows belong to 'demo'. New rows take the connection's tenant automatically;
--    if no tenant is set, the default is NULL and NOT NULL makes the insert fail loudly.
ALTER TABLE documents ADD COLUMN tenant_id text REFERENCES tenants (id);
ALTER TABLE pages     ADD COLUMN tenant_id text REFERENCES tenants (id);
ALTER TABLE chunks    ADD COLUMN tenant_id text REFERENCES tenants (id);
UPDATE documents SET tenant_id = 'demo';
UPDATE pages     SET tenant_id = 'demo';
UPDATE chunks    SET tenant_id = 'demo';
ALTER TABLE documents ALTER COLUMN tenant_id SET NOT NULL,
                      ALTER COLUMN tenant_id SET DEFAULT current_setting('app.tenant_id', true);
ALTER TABLE pages     ALTER COLUMN tenant_id SET NOT NULL,
                      ALTER COLUMN tenant_id SET DEFAULT current_setting('app.tenant_id', true);
ALTER TABLE chunks    ALTER COLUMN tenant_id SET NOT NULL,
                      ALTER COLUMN tenant_id SET DEFAULT current_setting('app.tenant_id', true);

-- 2. Row-level security: rows are visible, and writable, only for the connection's tenant.
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE pages     ENABLE ROW LEVEL SECURITY;
ALTER TABLE chunks    ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON documents
    USING (tenant_id = current_setting('app.tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
CREATE POLICY tenant_isolation ON pages
    USING (tenant_id = current_setting('app.tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true));
CREATE POLICY tenant_isolation ON chunks
    USING (tenant_id = current_setting('app.tenant_id', true))
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true));

-- 3. The app's own user. Superusers (like 'regrag') skip RLS, so the app must not use one.
--    Local development password only.
CREATE ROLE regrag_app LOGIN PASSWORD 'regrag_app';
GRANT SELECT ON tenants TO regrag_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON documents, pages, chunks, chunks_fixed TO regrag_app;
GRANT USAGE ON SEQUENCE chunks_id_seq TO regrag_app;