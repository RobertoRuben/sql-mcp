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
            return "No se encontraron vistas en la base de datos."
        return "\n".join(views)


@mcp.tool(
    name="get_table_schema",
    description="Returns the DDL (structure and columns) for one or MULTIPLE tables. Use this after 'list_tables'. Efficiency: Request all relevant tables in a single call (e.g., 'Users, Orders').",
)
async def get_table_schema(table_names: str) -> str:
    """Retrieves the schema definition (DDL) for one or more tables in PARALLEL.

    This tool supports batch processing. The LLM should request all schemas
    relevant to the user's query in a single execution to optimize latency
    and context usage. It creates concurrent database sessions to fetch
    definitions simultaneously.

    It also includes logic to automatically inject the 'Variables' data dictionary
    when 'TBL_ProyeccionesPimiento' is requested.

    Args:
        table_names (str): A comma-separated list of table names to inspect
            (e.g., "Usuario, Fundo, Lote").

    Returns:
        str: A formatted string containing the combined schemas for all
            requested tables, separated by clear delimiters.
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
    """
    Ejecuta un procedimiento almacenado con los parámetros dados.

    Args:
        procedure_name (str): Nombre del procedimiento almacenado.
        params (dict, opcional): Parámetros a pasar al procedimiento.

    Returns:
        str: Resultado del procedimiento o mensaje de error.
    """
    if params is None:
        params = {}

    async with get_sql_service() as service:
        try:
            results = await service.execute_stored_procedure(procedure_name, params)
            if not results:
                return "El procedimiento se ejecutó correctamente pero no devolvió resultados."
            return str(results)
        except ValueError as e:
            return f"Error al ejecutar el procedimiento: {str(e)}"


@mcp.tool(
    name="execute_sql_select",
    description="Executes a read-only T-SQL SELECT query on Microsoft SQL Server. Do NOT use for metadata exploration.",
    tags={"database", "query", "sql", "sql-server", "t-sql"},
)
async def execute_sql_query(query: str, ctx: Context) -> str:
    """Executes a read-only T-SQL query against the Microsoft SQL Server database.

    This tool is designed to be the final step in the data retrieval workflow.
    It enforces strict read-only permissions (SELECT only) and directs metadata
    queries to their specific tools.

    IMPORTANT:
    - This is a Microsoft SQL Server database (T-SQL).
    - Do NOT use SQLite commands like 'sqlite_master'.
    - Do NOT query INFORMATION_SCHEMA directly; use 'list_tables' or 'get_table_schema'.
    - Use 'TOP n' instead of 'LIMIT n' for pagination.

    Args:
        query (str): The raw T-SQL SELECT query to execute.
        ctx (Context): The MCP execution context, used for logging info to the client.

    Returns:
        str: A string representation of the query results (list of dictionaries)
            or a descriptive message if no rows are found or an error occurs.
    """
    ctx.info(f"Executing SQL: {query}")

    upper_query = query.upper()
    if "INFORMATION_SCHEMA" in upper_query or "SYS.TABLES" in upper_query:
        return (
            "ERROR: Direct queries to schema metadata are restricted. "
            "Please use the 'list_tables' tool to see available tables, "
            "or the 'get_table_schema' tool to inspect table columns."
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
                "HINT: If the error is about invalid object names, please verify "
                "the table name using 'list_tables' and column names using "
                "'get_table_schema'."
            )


if __name__ == "__main__":
    mcp.run()
