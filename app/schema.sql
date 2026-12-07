CREATE TABLE IF NOT EXISTS users(id VARCHAR(36) PRIMARY KEY,email VARCHAR(320) UNIQUE NOT NULL,password TEXT NOT NULL,role VARCHAR(20) NOT NULL,department TEXT NOT NULL,active INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS documents(id VARCHAR(36) PRIMARY KEY,number TEXT NOT NULL,kind TEXT NOT NULL,subject TEXT NOT NULL,agency TEXT,body TEXT,due TEXT,confidential INTEGER NOT NULL,owner VARCHAR(36) REFERENCES users(id),assignee VARCHAR(36) REFERENCES users(id),reviewer VARCHAR(36) REFERENCES users(id),created TEXT NOT NULL,completed TEXT,status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS workflow(id VARCHAR(36) PRIMARY KEY,document VARCHAR(36) REFERENCES documents(id),actor VARCHAR(36) REFERENCES users(id),action TEXT,note TEXT,created TEXT);
CREATE TABLE IF NOT EXISTS audit(id VARCHAR(36) PRIMARY KEY,actor VARCHAR(36),action TEXT,target TEXT,created TEXT);
CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);
CREATE INDEX IF NOT EXISTS idx_documents_assignee ON documents(assignee);
