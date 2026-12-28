from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from dal_pages.a_dal_main_table import (
    model_and_mix_existing,
    get_main_table,
    get_model_by_model_and_mix,
    insert_row_main_table,
    patch_row_main_table,
    delete_row_main_table,
    get_floors_json,
    add_floor,
    remove_floor,
    FLOORS_JSON_PATH

)

main_table_router = APIRouter(
    prefix="/main_table",
    tags=["main_table"]
)


class Floor(BaseModel):
    floor: str = Field(...,min_length=1,max_length=20)

class GetRowMainTable(BaseModel):
    model_number:       str = Field(..., min_length=6, max_length=10)
    mix:                str = Field(..., min_length=1, max_length=2)

class InsertRowMainTable(BaseModel):
    model_number :      str = Field(...,min_length=6,max_length=10)
    mix :               str = Field(...,min_length=1,max_length=2)
    floor :             str = Field(...,min_length=1,max_length=20)
    count :             int = Field(...,gt=0)
    locating_name :     str = Field(...,min_length=1,max_length=10)
    locating_number :   int = Field(...,ge=0)


class PatchRowMainTable(BaseModel):
    model_number:       str           = Field(..., min_length=6, max_length=10)
    mix:                str           = Field(..., min_length=1, max_length=2)
    floor:              Optional[str] = Field(None, min_length=1, max_length=20)
    count:              Optional[int] = Field(None, gt=0)
    locating_name:      Optional[str] = Field(None, min_length=1, max_length=10)
    locating_number:    Optional[int] = Field(None, ge=0)


@main_table_router.get("/table")
def get_main_table_router():
    table = get_main_table()
    if table is None:
        raise HTTPException(status_code=404, detail="Table not found")
    return {
        "status": "success",
        "data": table
    }

@main_table_router.get("/floors_js")
def get_floors_json_router():
    j = get_floors_json()
    if j is None:
        raise HTTPException(status_code=404, detail="Floors JSON not found")
    return {
        "status": "success",
        "data": j
    }

@main_table_router.get("/model_and_mix")
def get_model_and_mix_router(to_get:GetRowMainTable):
    model_info = get_model_by_model_and_mix(model_number=to_get.model_number,
                                            mix=to_get.mix)
    if model_info is None:
        raise HTTPException(status_code=404, detail="Model&Mix not found")

    return {
        "status": "success",
        "data": model_info
    }

@main_table_router.post("/row")
def insert_row_main_table_router(to_insert:InsertRowMainTable):
    exists = model_and_mix_existing(model_valid=to_insert.model_number,
                                    mix_valid=to_insert.mix)
    if exists:
        return {"status": "failure", "data": "already exists"}

    inserted_number = insert_row_main_table(**to_insert.model_dump())
    if inserted_number is None:
        raise HTTPException(status_code=404, detail="Insert row failed(floor_valdition_error)")
    elif inserted_number == 5:
        raise HTTPException(status_code=404, detail="Insert row failed(exception)")
    return {
        "status": "success",
        "data": get_model_by_model_and_mix(model_number=to_insert.model_number,
                                           mix=to_insert.mix)
    }

@main_table_router.post("/floor")
def add_floor_router(floor_str:Floor):
    added = add_floor(floor_str=floor_str.floor)
    if not added:
        raise HTTPException(status_code=404, detail="Floor already exists")

    return {
        "status": "success",
        "data": True
    }

@main_table_router.patch("/patch")
def patch_row_main_table_router(to_patch:PatchRowMainTable):
    patched_number = patch_row_main_table(**to_patch.model_dump())

    if patched_number == 1:
        raise HTTPException(status_code=404, detail="Patch row failed(no parameters field)")

    elif patched_number == 2:
        raise HTTPException(status_code=404, detail="Patch row failed(model_number or mix not exists)")

    elif patched_number == 3:
        raise HTTPException(status_code=404, detail="Patch row failed(Integrity exception)")

    elif patched_number == 4:
        raise HTTPException(status_code=404, detail="Patch row failed(floor_valdition_error)")

    return {
        "status": "success",
        "data": get_model_by_model_and_mix(model_number=to_patch.model_number,
                                           mix=to_patch.mix)
    }

@main_table_router.delete("/floor")
def remove_floor_router(floor_str:Floor):
    removed = remove_floor(floor_str=floor_str.floor)

    if removed == 1:
        raise HTTPException(status_code=404, detail=f"{FLOORS_JSON_PATH} not found")

    elif removed == 2:
        raise HTTPException(status_code=404, detail="Floor not found")

    elif removed == 3:
        raise HTTPException(status_code=404, detail="another floor popped")

    return {
        "status": "success",
        "data": True
    }

@main_table_router.delete("/delete")
def delete_by_number_and_mix_router(to_delete:GetRowMainTable):
    deleted_number = delete_row_main_table(**to_delete.model_dump())

    if not deleted_number:
        raise HTTPException(status_code=404, detail="Delete row failed in main_table")

    return {
        "status": "success",
        "data" : True
    }