"""One-time transfer between private Gauge databases. Never log rows or URLs."""
import os
import subprocess
import sys

import psycopg

TABLES = ('alembic_version', 'datasets', 'sessions', 'runs', 'results')


def tables(conn):
    return sorted(row[0] for row in conn.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname=current_schema()"
    ))


def rows(conn, table):
    # Only called with a constant table name from TABLES.
    return sorted(row[0] for row in conn.execute(
        f"SELECT row_to_json(x)::text FROM {table} x"
    ))


def transfer():
    source = os.environ["DATABASE_URL"]
    target = os.environ["GAUGE_TARGET_URL"]
    if source == target or ".neon.tech/" not in target or "sslmode=require" not in target:
        raise ValueError("Expected distinct source and TLS target")
    print("Checking source schema")
    with psycopg.connect(source, connect_timeout=15) as a:
        a.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        if tables(a) != sorted(TABLES):
            raise ValueError("Unexpected source schema")
        print("Applying schema on destination")
        os.environ["DATABASE_URL"] = target
        subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True)
        with psycopg.connect(target, connect_timeout=15) as b:
            if tables(b) != sorted(TABLES):
                raise ValueError("Unexpected destination schema")
            for table in TABLES:
                data = rows(a, table)
                if data and not rows(b, table):
                    with a.cursor().copy(f"COPY {table} TO STDOUT") as reader:
                        with b.cursor().copy(f"COPY {table} FROM STDIN") as writer:
                            for block in reader:
                                writer.write(block)
                if data != rows(b, table):
                    raise ValueError("Destination mismatch")
                print("Verified", table, len(data))
    print("Gauge copy committed")


if __name__ == "__main__":
    try:
        transfer()
    except Exception as exc:
        print("Transfer stopped", type(exc).__name__, getattr(exc, "sqlstate", None))
        sys.exit(1)
    os.execl(sys.executable, sys.executable, "-m", "app.hosted")
