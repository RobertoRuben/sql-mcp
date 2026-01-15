from abc import ABC, abstractmethod
from typing import Any


class ISqlService(ABC):
    """Interface for SQL database service operations.

    This abstract base class defines the contract for interacting with
    SQL databases. It enforces a standard structure for retrieving schemas
    and executing queries across different database implementations.
    """

    @abstractmethod
    async def get_all_tables(self) -> list[str]:
        """Retrieves a list of all table names in the database.

        Returns:
            list[str]: A list containing the names of all base tables
                found in the database.
        """
        pass

    @abstractmethod
    async def get_table_schema(self, table_name: str) -> str:
        """Retrieves the schema definition for a specific table.

        Args:
            table_name (str): The name of the table to inspect.

        Returns:
            str: A string representation of the table's schema (e.g., DDL
                statements or a formatted column list).
        """
        pass

    @abstractmethod
    async def get_views(self) -> list[str]:
        """Retrieves a list of all view names in the database.

        Returns:
            list[str]: A list containing the names of all views
                found in the database.
        """
        return []

    @abstractmethod
    async def get_user_stored_procedures(self) -> list[str]:
        """Retrieves a list of all stored procedure names in the database.

        Returns:
            list[str]: A list containing the names of all stored procedures
                found in the database.
        """
        return []

    @abstractmethod
    async def execute_stored_procedure(
        self, procedure_name: str, params: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Executes a stored procedure with the given parameters.

        Args:
            procedure_name (str): The name of the stored procedure to execute.
            params (dict[str, Any]): A dictionary of parameters to pass to the
                stored procedure.

        Returns:
            list[dict[str, Any]]: A list of dictionaries representing the
                result set returned by the stored procedure.
        """
        return []

    @abstractmethod
    async def execute_query(self, query: str) -> list[dict[str, Any]]:
        """Executes a raw SQL query and returns the results.

        Args:
            query (str): The raw SQL query string to execute.

        Returns:
            list[dict[str, Any]]: A list of dictionaries where each dictionary
                represents a row, with column names as keys and cell data as values.
        """
        pass
