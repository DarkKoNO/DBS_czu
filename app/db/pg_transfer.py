"""Copy whole schemas from one PostgreSQL server to another (the move to a new major version, phase 3).

The bundled package (zonky) has no pg_dump / pg_restore, so the user schemas (my database, example copies,
the usage table) are copied here through two connections: collations, sequences, functions, tables with their
data (COPY), keys and checks, indexes, foreign keys, views, triggers and the sequence values. Objects this
module does not know (domains, enums, rules, policies, inheritance, partitions, ...) stop the move BEFORE
anything is written (`TransferError`); the caller then keeps the old version, nothing is lost.

Both connections use search_path = pg_catalog, so the definitions PostgreSQL gives back (pg_get_*def) name
every user object with its schema.
"""
from __future__ import annotations

from typing import Any

from psycopg import sql as pgsql


class TransferError(Exception):
    pass


def _q(*parts: str) -> pgsql.Composed:
    return pgsql.SQL(".").join(pgsql.Identifier(p) for p in parts)


def _rows(conn: Any, query: str, schemas: list[str]) -> list[tuple]:
    return conn.execute(query, (schemas,)).fetchall()


UNSUPPORTED = [
    ("domain / enum / range / composite type",
     """SELECT n.nspname || '.' || t.typname FROM pg_type t JOIN pg_namespace n ON n.oid = t.typnamespace
        WHERE n.nspname = ANY(%s) AND (t.typtype IN ('d', 'e', 'r', 'm')
              OR (t.typtype = 'c' AND (SELECT relkind FROM pg_class WHERE oid = t.typrelid) = 'c'))"""),
    ("foreign / partitioned table",
     """SELECT n.nspname || '.' || c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = ANY(%s) AND c.relkind IN ('f', 'p')"""),
    ("table inheritance",
     """SELECT n.nspname || '.' || c.relname FROM pg_inherits i JOIN pg_class c ON c.oid = i.inhrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = ANY(%s)"""),
    ("rule",
     """SELECT n.nspname || '.' || c.relname || ' ' || r.rulename FROM pg_rewrite r JOIN pg_class c ON c.oid = r.ev_class
        JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = ANY(%s) AND r.rulename <> '_RETURN'"""),
    ("row level security policy",
     """SELECT n.nspname || '.' || c.relname || ' ' || p.polname FROM pg_policy p JOIN pg_class c ON c.oid = p.polrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = ANY(%s)"""),
    ("aggregate / window function",
     """SELECT n.nspname || '.' || p.proname FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = ANY(%s) AND p.prokind IN ('a', 'w')"""),
    ("operator",
     """SELECT n.nspname || '.' || o.oprname FROM pg_operator o JOIN pg_namespace n ON n.oid = o.oprnamespace
        WHERE n.nspname = ANY(%s)"""),
]


def check_supported(src: Any, schemas: list[str]) -> None:
    problems = []
    for what, query in UNSUPPORTED:
        found = [r[0] for r in _rows(src, query, schemas)]
        if found:
            problems.append(f"{what}: {', '.join(found[:3])}")
    if problems:
        raise TransferError("objects the move does not support: " + "; ".join(problems))


def object_counts(conn: Any, schemas: list[str]) -> dict[str, int]:
    """Numbers of objects per schema and kind (compared after the move together with the row counts)."""
    counts: dict[str, int] = {}
    for schema, kind, n in conn.execute("""
            SELECT n.nspname, 'rel:' || c.relkind::text, count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = ANY(%(s)s) GROUP BY 1, 2
            UNION ALL
            SELECT n.nspname, 'con:' || con.contype::text, count(*) FROM pg_constraint con
            JOIN pg_namespace n ON n.oid = con.connamespace WHERE n.nspname = ANY(%(s)s) AND con.contype <> 'n' GROUP BY 1, 2
            UNION ALL
            SELECT n.nspname, 'proc', count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = ANY(%(s)s) GROUP BY 1, 2
            UNION ALL
            SELECT n.nspname, 'trigger', count(*) FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = ANY(%(s)s) AND NOT t.tgisinternal GROUP BY 1, 2
            """, {"s": schemas}).fetchall():
        counts[f"{schema}#{kind}"] = n
    return counts


def _collations(src: Any, dst: Any, schemas: list[str]) -> None:
    cols = {r[0] for r in src.execute("SELECT attname FROM pg_attribute WHERE attrelid = 'pg_collation'::regclass")}
    locale_col = "colllocale" if "colllocale" in cols else "colliculocale"
    for schema, name, provider, collate, ctype, locale, deterministic in _rows(src, f"""
            SELECT n.nspname, c.collname, c.collprovider, c.collcollate, c.collctype, c.{locale_col},
                   c.collisdeterministic
            FROM pg_collation c JOIN pg_namespace n ON n.oid = c.collnamespace WHERE n.nspname = ANY(%s)""", schemas):
        if provider == "i":
            opts = pgsql.SQL("provider = icu, locale = {}").format(pgsql.Literal(locale))
        else:
            opts = pgsql.SQL("provider = libc, lc_collate = {}, lc_ctype = {}").format(
                pgsql.Literal(collate), pgsql.Literal(ctype))
        if not deterministic:
            opts = pgsql.SQL("{}, deterministic = false").format(opts)
        dst.execute(pgsql.SQL("CREATE COLLATION {} ({})").format(_q(schema, name), opts))


def _sequences(src: Any, dst: Any, schemas: list[str]) -> list[tuple[str, str]]:
    """Free-standing and serial sequences (identity sequences come with their column). Returns all sequences."""
    rows = _rows(src, """
        SELECT n.nspname, c.relname, format_type(s.seqtypid, NULL), s.seqstart, s.seqincrement, s.seqmin, s.seqmax,
               s.seqcache, s.seqcycle,
               EXISTS (SELECT 1 FROM pg_depend d WHERE d.objid = c.oid AND d.deptype = 'i') AS identity
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace JOIN pg_sequence s ON s.seqrelid = c.oid
        WHERE n.nspname = ANY(%s) AND c.relkind = 'S'""", schemas)
    for schema, name, typ, start, inc, mn, mx, cache, cycle, identity in rows:
        if identity:
            continue
        dst.execute(pgsql.SQL("CREATE SEQUENCE {} AS {} INCREMENT {} MINVALUE {} MAXVALUE {} START {} CACHE {} {}")
                    .format(_q(schema, name), pgsql.SQL(typ), inc, mn, mx, start, cache,
                            pgsql.SQL("CYCLE" if cycle else "NO CYCLE")))
    return [(r[0], r[1]) for r in rows]


def _functions(src: Any, dst: Any, schemas: list[str]) -> None:
    dst.execute("SET check_function_bodies = off")          # bodies may use tables created later
    for (definition,) in _rows(src, """
            SELECT pg_get_functiondef(p.oid) FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = ANY(%s) AND p.prokind IN ('f', 'p') ORDER BY p.oid""", schemas):
        dst.execute(definition)


def _tables(src: Any, dst: Any, schemas: list[str]) -> list[tuple[str, str, list[str]]]:
    """CREATE TABLE with the columns (types, collations, defaults, NOT NULL, identity, generated).
    Returns (schema, table, columns to copy)."""
    tables = _rows(src, """
        SELECT c.oid, n.nspname, c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = ANY(%s) AND c.relkind = 'r' ORDER BY c.oid""", schemas)
    out = []
    for oid, schema, table in tables:
        cols = src.execute("""
            SELECT a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull, a.attidentity, a.attgenerated,
                   pg_get_expr(d.adbin, d.adrelid),
                   CASE WHEN a.attcollation <> t.typcollation THEN cn.nspname END, co.collname
            FROM pg_attribute a JOIN pg_type t ON t.oid = a.atttypid
            LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
            LEFT JOIN pg_collation co ON co.oid = a.attcollation AND a.attcollation <> t.typcollation
            LEFT JOIN pg_namespace cn ON cn.oid = co.collnamespace
            WHERE a.attrelid = %s AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum""", (oid,)).fetchall()
        parts, copy_cols = [], []
        for name, typ, notnull, identity, generated, default, coll_schema, coll in cols:
            p = [pgsql.Identifier(name), pgsql.SQL(typ)]
            if coll:
                p.append(pgsql.SQL("COLLATE {}").format(_q(coll_schema, coll) if coll_schema != "pg_catalog"
                                                        else pgsql.Identifier(coll)))
            if generated == "s":
                p.append(pgsql.SQL("GENERATED ALWAYS AS ({}) STORED").format(pgsql.SQL(default)))
            elif identity:
                p.append(pgsql.SQL("GENERATED ALWAYS AS IDENTITY" if identity == "a"
                                   else "GENERATED BY DEFAULT AS IDENTITY"))
            elif default is not None:
                p.append(pgsql.SQL("DEFAULT {}").format(pgsql.SQL(default)))
            if notnull:
                p.append(pgsql.SQL("NOT NULL"))
            parts.append(pgsql.SQL(" ").join(p))
            if generated != "s":
                copy_cols.append(name)
        dst.execute(pgsql.SQL("CREATE TABLE {} ({})").format(_q(schema, table), pgsql.SQL(", ").join(parts)))
        out.append((schema, table, copy_cols))
    return out


def _copy_data(src: Any, dst: Any, tables: list[tuple[str, str, list[str]]]) -> None:
    for schema, table, cols in tables:
        if not cols:
            continue
        col_list = pgsql.SQL(", ").join(pgsql.Identifier(c) for c in cols)
        out_sql = pgsql.SQL("COPY {} ({}) TO STDOUT").format(_q(schema, table), col_list)
        in_sql = pgsql.SQL("COPY {} ({}) FROM STDIN").format(_q(schema, table), col_list)
        # COPY FROM writes identity columns too (also GENERATED ALWAYS): the values stay as they were
        with src.cursor().copy(out_sql) as copy_out, dst.cursor().copy(in_sql) as copy_in:
            for data in copy_out:
                copy_in.write(data)


def _constraints(src: Any, dst: Any, schemas: list[str], foreign: bool) -> None:
    cond = "con.contype = 'f'" if foreign else "con.contype IN ('p', 'u', 'c', 'x')"
    for schema, table, name, definition in _rows(src, f"""
            SELECT n.nspname, c.relname, con.conname, pg_get_constraintdef(con.oid)
            FROM pg_constraint con JOIN pg_class c ON c.oid = con.conrelid JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = ANY(%s) AND {cond} AND con.conislocal
            ORDER BY CASE con.contype WHEN 'p' THEN 0 ELSE 1 END, con.oid""", schemas):
        dst.execute(pgsql.SQL("ALTER TABLE {} ADD CONSTRAINT {} {}").format(
            _q(schema, table), pgsql.Identifier(name), pgsql.SQL(definition)))


def _indexes(src: Any, dst: Any, schemas: list[str]) -> None:
    for (definition,) in _rows(src, """
            SELECT pg_get_indexdef(i.indexrelid) FROM pg_index i JOIN pg_class c ON c.oid = i.indexrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = ANY(%s) AND NOT EXISTS (SELECT 1 FROM pg_constraint con WHERE con.conindid = i.indexrelid)
            ORDER BY i.indexrelid""", schemas):
        dst.execute(definition)


def _views(src: Any, dst: Any, schemas: list[str]) -> None:
    """Views and materialized views; created in rounds, so a view on a view waits for the other one."""
    pending = _rows(src, """
        SELECT n.nspname, c.relname, c.relkind, pg_get_viewdef(c.oid), c.reloptions
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = ANY(%s) AND c.relkind IN ('v', 'm') ORDER BY c.oid""", schemas)
    while pending:
        failed, last_error = [], None
        for schema, name, kind, definition, options in pending:
            body = definition.strip().rstrip(";")
            with_opts = pgsql.SQL(" WITH ({})").format(pgsql.SQL(", ").join(pgsql.SQL(o) for o in options)) \
                if options and kind == "v" else pgsql.SQL("")
            stmt = pgsql.SQL("CREATE {} {}{} AS {}").format(
                pgsql.SQL("MATERIALIZED VIEW" if kind == "m" else "VIEW"), _q(schema, name), with_opts, pgsql.SQL(body))
            dst.execute("SAVEPOINT view")
            try:
                dst.execute(stmt)
                dst.execute("RELEASE SAVEPOINT view")
            except Exception as e:                 # another view it uses is not there yet
                dst.execute("ROLLBACK TO SAVEPOINT view")
                failed.append((schema, name, kind, definition, options))
                last_error = e
        if len(failed) == len(pending):
            raise TransferError(f"views could not be created: {last_error}")
        pending = failed


def _triggers(src: Any, dst: Any, schemas: list[str]) -> None:
    for (definition,) in _rows(src, """
            SELECT pg_get_triggerdef(t.oid) FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = ANY(%s) AND NOT t.tgisinternal
            ORDER BY t.oid""", schemas):
        dst.execute(definition)


def _sequence_owners_and_values(src: Any, dst: Any, schemas: list[str], sequences: list[tuple[str, str]]) -> None:
    for schema, seq, table, column in _rows(src, """
            SELECT n.nspname, s.relname, t.relname, a.attname
            FROM pg_depend d JOIN pg_class s ON s.oid = d.objid AND s.relkind = 'S'
            JOIN pg_namespace n ON n.oid = s.relnamespace
            JOIN pg_class t ON t.oid = d.refobjid JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = d.refobjsubid
            WHERE n.nspname = ANY(%s) AND d.deptype = 'a'""", schemas):
        dst.execute(pgsql.SQL("ALTER SEQUENCE {} OWNED BY {}.{}").format(
            _q(schema, seq), _q(schema, table), pgsql.Identifier(column)))
    for schema, seq in sequences:
        last, called = src.execute(pgsql.SQL("SELECT last_value, is_called FROM {}").format(_q(schema, seq))).fetchone()
        dst.execute("SELECT setval(%s::regclass, %s, %s)",
                    (pgsql.SQL("{}").format(_q(schema, seq)).as_string(dst), last, called))


def transfer_schemas(src: Any, dst: Any, schemas: list[str]) -> None:
    """Copy `schemas` from the connection `src` to `dst` (both autocommit=False; dst is committed at the end).
    Raises TransferError for unsupported objects (before writing anything) or a failed step."""
    for conn in (src, dst):
        conn.execute("SET search_path = pg_catalog")
    check_supported(src, schemas)
    try:
        for schema in schemas:
            dst.execute(pgsql.SQL("CREATE SCHEMA {}").format(pgsql.Identifier(schema)))
        _collations(src, dst, schemas)
        sequences = _sequences(src, dst, schemas)
        _functions(src, dst, schemas)
        tables = _tables(src, dst, schemas)
        _copy_data(src, dst, tables)
        _constraints(src, dst, schemas, foreign=False)
        _indexes(src, dst, schemas)
        _constraints(src, dst, schemas, foreign=True)
        _views(src, dst, schemas)
        _triggers(src, dst, schemas)
        _sequence_owners_and_values(src, dst, schemas, sequences)
        dst.commit()
    except TransferError:
        dst.rollback()
        raise
    except Exception as e:
        dst.rollback()
        raise TransferError(f"{type(e).__name__}: {e}") from e
    finally:
        src.rollback()
