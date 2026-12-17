from pydantic import BaseModel


class ColumnSchema(BaseModel):
    name: str
    type: str
    nullable: bool


class ForeignKeySchema(BaseModel):
    column: list[str]
    references_table: str
    references_column: list[str]


class TableSchema(BaseModel):
    columns: list[ColumnSchema]
    foreign_keys: list[ForeignKeySchema]


class DatabaseSchemaResponse(BaseModel):
    tables: dict[str, TableSchema]


class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    question: str
    sql: str
    results: list[dict]
    row_count: int
    processing_time: float
