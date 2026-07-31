#!/bin/bash
set -e

echo "======================================"
echo "Creating THALAMUS database..."
echo "======================================"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE USER ${THALAMUS_DB_USER} WITH PASSWORD '${THALAMUS_DB_PASSWORD}';
    CREATE DATABASE ${THALAMUS_DB_NAME} OWNER ${THALAMUS_DB_USER};
    
    \c ${THALAMUS_DB_NAME}
    CREATE SCHEMA ${THALAMUS_DB_SCHEMA} AUTHORIZATION ${THALAMUS_DB_USER};
    GRANT ALL PRIVILEGES ON SCHEMA ${THALAMUS_DB_SCHEMA} TO ${THALAMUS_DB_USER};
    ALTER USER ${THALAMUS_DB_USER} SET search_path TO ${THALAMUS_DB_SCHEMA};
EOSQL

echo "======================================"
echo "Creating n8n database..."
echo "======================================"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE USER ${DB_POSTGRESDB_USER} WITH PASSWORD '${DB_POSTGRESDB_PASSWORD}';
    CREATE DATABASE ${DB_POSTGRESDB_DATABASE} OWNER ${DB_POSTGRESDB_USER};
    
    \c ${DB_POSTGRESDB_DATABASE}
    CREATE SCHEMA ${DB_POSTGRESDB_SCHEMA} AUTHORIZATION ${DB_POSTGRESDB_USER};
    GRANT ALL PRIVILEGES ON SCHEMA ${DB_POSTGRESDB_SCHEMA} TO ${DB_POSTGRESDB_USER};
    ALTER USER ${DB_POSTGRESDB_USER} SET search_path TO ${DB_POSTGRESDB_SCHEMA};
EOSQL

echo "======================================"
echo "Initializing THALAMUS schema..."
echo "======================================"

psql -v ON_ERROR_STOP=1 --username "${THALAMUS_DB_USER}" --dbname "${THALAMUS_DB_NAME}" \
    -v thalamus_schema="${THALAMUS_DB_SCHEMA}" \
     -f /docker-entrypoint-initdb.d/thalamus.sql.txt

echo "======================================"
echo "Database initialization completed!"
echo "======================================"