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
echo "Creating LITELLM database..."
echo "======================================"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE USER ${LITELLM_DB_USER} WITH PASSWORD '${LITELLM_DB_PASSWORD}';
    CREATE DATABASE ${LITELLM_DB_NAME} OWNER ${LITELLM_DB_USER};
    GRANT ALL PRIVILEGES ON DATABASE ${LITELLM_DB_NAME} TO ${LITELLM_DB_USER};
    
    \c ${LITELLM_DB_NAME}
    CREATE SCHEMA ${LITELLM_DB_SCHEMA} AUTHORIZATION ${LITELLM_DB_USER};
    GRANT ALL PRIVILEGES ON SCHEMA ${LITELLM_DB_SCHEMA} TO ${LITELLM_DB_USER};
    ALTER USER ${LITELLM_DB_USER} SET search_path TO ${LITELLM_DB_SCHEMA}, public;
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