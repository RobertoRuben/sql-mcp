import asyncio
from fastmcp import Context, FastMCP

from app.service.dependencies import get_sql_service
from app.settings import get_settings

settings = get_settings()

mcp = FastMCP(name=settings.mcp_app_name, version=settings.mcp_app_version)


@mcp.tool(
    name="list_tables",
    description="Lists all available tables in the database. ALWAYS use this tool first to understand the database structure before writing any queries.",
)
async def list_tables() -> str:
    """Retrieves a list of all available base tables in the database.

    This tool serves as the mandatory entry point for database exploration,
    allowing the LLM to discover what data entities exist before attempting
    any queries or schema inspections.

    Returns:
        str: A newline-separated string containing the names of all base tables
            found in the database.
    """
    async with get_sql_service() as service:
        tables = await service.get_all_tables()
        return "\n".join(tables)


@mcp.tool(
    name="list_views",
    description="Lists all available views in the database.",
    tags={"database", "views", "sql-server"},
)
async def list_views() -> str:
    """Retrieves a list of all available views in the database.

    Returns:
        str: A newline-separated string containing the names of all views
            found in the database.
    """
    async with get_sql_service() as service:
        views = await service.get_views()
        if not views:
            return "No views found in the database."
        return "\n".join(views)


@mcp.tool(
    name="list_stored_procedures",
    description="Lists all user-defined stored procedures (dbo schema). Use this to discover available procedures before executing them.",
    tags={"database", "stored_procedures", "sql-server"},
)
async def list_stored_procedures() -> str:
    """Retrieves a list of all user-defined stored procedures.

    Returns:
        str: A newline-separated string containing the names of procedures found.
    """
    async with get_sql_service() as service:
        procs = await service.get_user_stored_procedures()
        if not procs:
            return "No user-defined stored procedures found in 'dbo' schema."
        return "\n".join(procs)


@mcp.tool(
    name="get_table_schema",
    description="Returns the DDL (structure and columns) for one or MULTIPLE tables. Use this after 'list_tables'. Efficiency: Request all relevant tables in a single call.",
)
async def get_table_schema(table_names: str) -> str:
    """Retrieves the schema definition (DDL) for one or more tables in PARALLEL.

    This tool supports batch processing. The LLM should request all schemas
    relevant to the user's query in a single execution to optimize latency
    and context usage.

    Args:
        table_names (str): A comma-separated list of table names to inspect
            (e.g., "Usuario, Fundo, Lote").

    Returns:
        str: A formatted string containing the combined schemas for all
            requested tables.
    """
    tables_to_query = [name.strip() for name in table_names.split(",") if name.strip()]

    if not tables_to_query:
        return "No valid table names provided."

    main_table = "TBL_ProyeccionesPimiento"
    dictionary_table = "Variables"

    tables_lower = [t.lower() for t in tables_to_query]

    if main_table.lower() in tables_lower:
        if dictionary_table.lower() not in tables_lower:
            tables_to_query.append(dictionary_table)

    async def fetch_single_schema(name: str) -> str:
        """Helper to fetch a single schema in its own session context."""
        try:
            async with get_sql_service() as service:
                schema = await service.get_table_schema(name)

                extra_note = ""
                if name.lower() == dictionary_table.lower():
                    extra_note = "\n-- NOTE: This table acts as a Data Dictionary for 'TBL_ProyeccionesPimiento'. Join or query this to understand column codes."

                return f"--- SCHEMA FOR: {name} ---{extra_note}\n{schema}"
        except ValueError as e:
            return f"--- ERROR FOR: {name} ---\nInvalid name or security restriction: {str(e)}"
        except Exception as e:
            return f"--- ERROR FOR: {name} ---\nCould not retrieve schema: {str(e)}"

    results = await asyncio.gather(*[fetch_single_schema(t) for t in tables_to_query])

    return "\n\n".join(results)


@mcp.tool(
    name="execute_stored_procedure",
    description="Executes a stored procedure with given parameters and returns the results.",
    tags={"database", "stored_procedure", "sql-server"},
)
async def execute_stored_procedure_tool(
    procedure_name: str, params: dict = None
) -> str:
    """Executes a stored procedure with the given parameters.

    Args:
        procedure_name (str): Name of the stored procedure.
        params (dict, optional): Parameters to pass to the procedure.

    Returns:
        str: Result of the procedure or error message.
    """
    if params is None:
        params = {}

    async with get_sql_service() as service:
        try:
            results = await service.execute_stored_procedure(procedure_name, params)
            if not results:
                return "The procedure executed successfully but returned no results (0 rows)."
            return str(results)
        except ValueError as e:
            return f"Error executing procedure: {str(e)}"
        except Exception as e:
            return f"Unexpected error executing procedure: {str(e)}"


@mcp.tool(
    name="execute_sql_select",
    description="Executes a read-only T-SQL SELECT query. Do NOT use for metadata exploration (use list_tools instead).",
    tags={"database", "query", "sql", "sql-server", "t-sql"},
)
async def execute_sql_query(query: str, ctx: Context) -> str:
    """Executes a read-only T-SQL query against the Microsoft SQL Server database.

    This tool enforces strict read-only permissions and handles logging.
    It blocks direct metadata access to guide the LLM towards dedicated tools.

    Args:
        query (str): The raw T-SQL SELECT query to execute.
        ctx (Context): The MCP execution context.

    Returns:
        str: Query results or error message.
    """
    ctx.info(f"Executing SQL: {query}")

    upper_query = query.upper()

    if (
        "INFORMATION_SCHEMA" in upper_query
        or "SYS.TABLES" in upper_query
        or "SYS.PROCEDURES" in upper_query
    ):
        return (
            "ERROR: Direct queries to schema metadata are restricted.\n"
            "To explore the database structure, please use the dedicated tools:\n"
            " - For Tables: use 'list_tables'\n"
            " - For Views: use 'list_views'\n"
            " - For Stored Procedures: use 'list_stored_procedures'\n"
            " - For Columns/Structure: use 'get_table_schema'"
        )

    async with get_sql_service() as service:
        try:
            results = await service.execute_query(query)

            if not results:
                return "The query executed successfully but returned 0 rows."

            return str(results)

        except ValueError as e:
            return (
                f"Error executing query: {str(e)}\n\n"
                "HINT: Verify object names using 'list_tables', 'list_views', or 'list_stored_procedures'."
            )


if __name__ == "__main__":
    mcp.run()
