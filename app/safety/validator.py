import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError, TokenError

MAX_LIMIT = 1000

ALLOWED_TABLES = {
    "accounts",
    "merchants",
    "categories",
    "transactions",
}

# Functions that must never be executed.
BLOCKED_FUNCTIONS = {
    # Execution delays
    "pg_sleep",
    "pg_sleep_for",
    "pg_sleep_until",
    # Server filesystem access
    "pg_read_file",
    "pg_read_binary_file",
    "pg_ls_dir",
    "pg_ls_logdir",
    "pg_ls_waldir",
    "pg_stat_file",
    "pg_readlink",
    "pg_file_read",
    "pg_write_file",
    "lo_import",
    "lo_export",
    # Database administration
    "pg_terminate_backend",
    "pg_cancel_backend",
    "pg_reload_conf",
    "pg_rotate_logfile",
    "pg_promote",
    "pg_create_restore_point",
    "pg_switch_wal",
    # Sequence modification
    "nextval",
    "setval",
    # Advisory locks
    "pg_advisory_lock",
    "pg_advisory_xact_lock",
    "pg_advisory_lock_shared",
    "pg_advisory_xact_lock_shared",
    "pg_advisory_unlock",
    "pg_advisory_unlock_all",
    "pg_advisory_unlock_shared",
}

# Only these functions are approved for generated analytics SQL.
ALLOWED_FUNCTIONS = {
    # Aggregate functions
    "count",
    "sum",
    "avg",
    "min",
    "max",
    "array_agg",
    "string_agg",
    "bool_and",
    "bool_or",
    # Numeric functions
    "round",
    "abs",
    "ceil",
    "ceiling",
    "floor",
    "trunc",
    "mod",
    "power",
    "sqrt",
    "sign",
    # String functions
    "lower",
    "upper",
    "trim",
    "btrim",
    "ltrim",
    "rtrim",
    "length",
    "char_length",
    "character_length",
    "concat",
    "concat_ws",
    "substring",
    "replace",
    "position",
    "left",
    "right",
    "split_part",
    "reverse",
    # Null handling and conditional expressions
    "coalesce",
    "nullif",
    "greatest",
    "least",
    # Date and time functions
    "date_trunc",
    "date_part",
    "to_char",
    "to_date",
    "to_timestamp",
    "age",
    "extract",
    "make_date",
    "make_interval",
    # Type conversion
    "cast",
    "to_number",
    # Statistical and mathematical functions
    "stddev",
    "stddev_pop",
    "stddev_samp",
    "variance",
    "var_pop",
    "var_samp",
    "corr",
    "covar_pop",
    "covar_samp",
    "percentile_cont",
    "percentile_disc",
    "current_date",
    "current_timestamp",
    "timestamp_trunc",
    # Window functions
    "row_number",
    "rank",
    "dense_rank",
    "lag",
    "lead",
    "first_value",
    "last_value",
    "ntile",
}


def validate_sql(sql: str) -> tuple[bool, str]:
    """Validate that SQL contains only one approved SELECT statement."""

    try:
        statements = sqlglot.parse(sql, read="postgres")

        if len(statements) != 1:
            return False, "Only one SQL statement is allowed."

        statement = statements[0]

        if not isinstance(statement, exp.Select):
            return False, "Only SELECT queries are allowed."

        # Check every SELECT, including nested queries.
        for select in statement.find_all(exp.Select):
            if select.args.get("locks"):
                return False, "SELECT locking clauses are not allowed."

            if select.args.get("into"):
                return False, "SELECT INTO is not allowed."

        # Require a valid LIMIT.
        limit = statement.args.get("limit")

        if limit is None:
            return False, "A LIMIT clause is required."

        limit_value = limit.expression

        if not isinstance(limit_value, exp.Literal) or not limit_value.is_int:
            return False, "LIMIT must be a positive integer."

        limit_number = int(limit_value.this)

        if limit_number <= 0 or limit_number > MAX_LIMIT:
            return False, f"LIMIT must be between 1 and {MAX_LIMIT}."

        # Validate tables in outer queries, JOINs, and subqueries.
        tables = statement.find_all(exp.Table)

        for table in tables:
            if table.db and table.db.lower() != "public":
                return False, "Only the public schema is allowed."

        unauthorized_tables = {table.name.lower() for table in tables} - ALLOWED_TABLES

        if unauthorized_tables:
            return False, (
                f"Unauthorized tables: {', '.join(sorted(unauthorized_tables))}"
            )
        for function in statement.find_all(exp.Anonymous):
            if isinstance(function.parent, exp.Dot):
                schema = function.parent.this.name.lower()

                if schema != "pg_catalog":
                    return False, "Only pg_catalog-qualified functions are allowed."
        # Extract built-in and anonymous function names.
        functions = {
            (
                function.name.lower()
                if isinstance(function, exp.Anonymous)
                else function.sql_name().lower()
            )
            for function in statement.find_all(exp.Func)
        }

        # Reject dangerous functions.
        blocked_functions = functions & BLOCKED_FUNCTIONS

        if blocked_functions:
            return False, (f"Blocked functions: {', '.join(sorted(blocked_functions))}")

        # Reject functions outside the approved allowlist.
        unapproved_functions = functions - ALLOWED_FUNCTIONS

        if unapproved_functions:
            return False, (
                f"Unapproved functions: {', '.join(sorted(unapproved_functions))}"
            )

        return True, "SQL query is valid."

    except (ParseError, TokenError):
        return False, "Invalid SQL syntax."
