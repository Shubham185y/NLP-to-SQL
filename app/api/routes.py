from fastapi import APIRouter, HTTPException

from app.api.schemas import DatabaseSchemaResponse, QueryRequest, QueryResponse
from app.core.generator import process_predefined_question, process_question
from app.db.schema import get_database_schema

router = APIRouter()


@router.get("/schema", response_model=DatabaseSchemaResponse)
def read_schema():
    return {"tables": get_database_schema()}


@router.post("/query", response_model=QueryResponse)
def query_database(request: QueryRequest):
    try:
        return process_question(request.question)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing your query.",
        ) from error


@router.post("/query/predefined", response_model=QueryResponse)
def query_predefined_database(request: QueryRequest):
    try:
        return process_predefined_question(request.question)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing your query.",
        ) from error
