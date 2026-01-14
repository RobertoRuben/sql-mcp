from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any

from ..interface import ISqlService


class SQLServiceImpl(ISqlService):
    """Implementation of ISqlService using SQLAlchemy for SQL Server.

    This class handles the actual communication with the database using an
    asynchronous session. It includes strict safety checks to ensure only
    read-only operations are executed.

    Attributes:
        session (AsyncSession): The active SQLAlchemy async session used for
            database interactions.
    """

    def __init__(self, session: AsyncSession):
        """Initializes the service with an active database session.

        Args:
            session (AsyncSession): The SQLAlchemy async session to be used
                for all database operations.
        """
        self.session = session

    async def get_all_tables(self) -> list[str]:
        """Retrieves a list of all table names in the database.

        It queries the `INFORMATION_SCHEMA.TABLES` system view to fetch
        only base tables, excluding views.

        Returns:
            list[str]: A list containing the names of all base tables found
                in the database.
        """
        query = text(
            "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
            "WHERE TABLE_TYPE = 'BASE TABLE'"
        )

        result = await self.session.execute(query)
        return [row[0] for row in result.all()]

    async def get_table_schema(self, table_name: str) -> str:
        """Retrieves the schema definition for a specific table.

        This method reconstructs a simplified DDL (Data Definition Language)
        representation of the table by querying `INFORMATION_SCHEMA.COLUMNS`.

        Args:
            table_name (str): The name of the table to inspect.

        Returns:
            str: A formatted string representing the table structure (columns
                and data types). Returns a "not found" message if the table
                does not exist.

        Raises:
            ValueError: If `table_name` contains invalid characters or looks
                like an SQL injection attempt.
        """
        if not table_name.isidentifier():
            raise ValueError(f"Invalid table name: {table_name}")

        query = text("""
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE 
            FROM INFORMATION_SCHEMA.COLUMNS 
            WHERE TABLE_NAME = :table
        """)

        result = await self.session.execute(query, {"table": table_name})
        rows = result.mappings().all()

        if not rows:
            return f"Table '{table_name}' not found or has no columns."

        lines = [f"TABLE {table_name} ("]
        for row in rows:
            nullable = "NULL" if row["IS_NULLABLE"] == "YES" else "NOT NULL"
            lines.append(f"  {row['COLUMN_NAME']} {row['DATA_TYPE']} {nullable},")
        lines.append(")")

        return "\n".join(lines)
    
    async def get_views(self) -> list[str]:
        """Retrieves a list of all view names in the database.

        It queries the `INFORMATION_SCHEMA.VIEWS` system view to fetch
        all views.

        Returns:
            list[str]: A list containing the names of all views found
                in the database.
        """
        query = text(
            "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.VIEWS"
        )

        result = await self.session.execute(query)
        return [row[0] for row in result.all()]
    
    async def execute_stored_procedure(self, procedure_name, params) -> list[dict[str, Any]]:
        """Executes a stored procedure with the given parameters.

        Args:
            procedure_name (str): The name of the stored procedure to execute.
            params (dict[str, Any]): A dictionary of parameters to pass to the
                stored procedure.

        Returns:
            list[dict[str, Any]]: A list of dictionaries representing the
                result set returned by the stored procedure.

        Raises:
            ValueError: If the procedure name is invalid or if a database
                execution error occurs.
        """
        if not procedure_name.isidentifier():
            raise ValueError(f"Invalid procedure name: {procedure_name}")

        param_placeholders = ", ".join(f":{key}" for key in params.keys())
        query = text(f"EXEC {procedure_name} {param_placeholders}")

        try:
            result = await self.session.execute(query, params)
            return [dict(row) for row in result.mappings().all()]

        except Exception as e:
            raise ValueError(f"Database Error: {str(e)}")

    async def execute_query(self, query: str) -> list[dict[str, Any]]:
        """Executes a raw SQL query safely.

        This method enforces a strict read-only policy. It validates that the
        query starts with SELECT and contains no modification keywords (INSERT,
        UPDATE, DELETE, etc.) before execution.

        Args:
            query (str): The raw SQL query string to execute.

        Returns:
            list[dict[str, Any]]: A list of dictionaries where each dictionary
                represents a row, with column names as keys and cell data as values.

        Raises:
            ValueError: If the query is not a SELECT statement, contains
                forbidden modification keywords, or if a database execution
                error occurs.
        """
        clean_sql = query.strip().upper()

        if not clean_sql.startswith("SELECT"):
            raise ValueError("Security Error: Only SELECT queries are allowed.")

        forbidden_keywords = [
            "INSERT",
            "UPDATE",
            "DELETE",
            "DROP",
            "ALTER",
            "TRUNCATE",
            "EXEC",
        ]
        if any(keyword in clean_sql for keyword in forbidden_keywords):
            raise ValueError("Security Error: Modification keywords detected.")

        try:
            result = await self.session.execute(text(query))
            
            return [dict(row) for row in result.mappings().all()]

        except Exception as e:
            raise ValueError(f"Database Error: {str(e)}")