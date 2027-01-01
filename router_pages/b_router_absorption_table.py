from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

main_table_router = APIRouter(
    prefix="/absorption_table",
    tags=["absorption_table"]
)