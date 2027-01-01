from typing import Optional
from fastapi import APIRouter, HTTPException
from openpyxl.styles import Alignment
from pydantic import BaseModel, Field
from openpyxl import load_workbook
from pathlib import Path
import pandas as pd

from dal_pages.a_dal_main_table import (
    model_and_mix_existing,
    get_main_table,
    get_model_by_model_and_mix,
    insert_row_main_table,
    patch_desktop_row_main_table,
    delete_row_main_table,
    get_floors_json,
    add_floor,
    remove_floor,
    FLOORS_JSON_PATH,
    create_main_table,
    update_location_main_table
)

main_table_router = APIRouter(
    prefix="/main_table",
    tags=["main_table"]
)

#--------------------   CLASSES    -----------------------

class Floor(BaseModel):
    floor: str = Field(..., min_length=1, max_length=20)

class GetRowMainTable(BaseModel):
    model_number: str = Field(..., min_length=6, max_length=10)
    mix: str = Field(..., min_length=1, max_length=2)

class Location(BaseModel):
    locating_floor: str = Field(..., min_length=1, max_length=20)
    locating_name: str = Field(..., min_length=0, max_length=20)
    locating_number: Optional[int] = Field(None, gt=0)

class UpdateLocationMainTable(BaseModel):
    locating_name: str = Field(..., min_length=0, max_length=20)
    locating_number: int = Field(..., gt=0)
    locating_floor: str = Field(..., min_length=1, max_length=20)
    model_number: str = Field(..., min_length=6, max_length=10)
    mix: str = Field(..., min_length=1, max_length=2)
    mode: str = Field(..., min_length=1, max_length=10)

class InsertRowMainTable(BaseModel):
    model_number: str = Field(..., min_length=6, max_length=10)
    mix: str = Field(..., min_length=1, max_length=2)
    count: int = Field(..., gt=0)
    locating_data: Location = Field(...)

class PatchRowMainTable(BaseModel):
    model_number: str = Field(..., min_length=6, max_length=10)
    mix: str = Field(..., min_length=1, max_length=2)
    count: Optional[int] = Field(None, gt=0)
    locating_data: Optional[Location] = Field(None)
    mode : Optional[str] = Field("admin", min_length=1, max_length=10)




#--------------------   INTERACT MAIN TABLE    -----------------------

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
def get_model_and_mix_router(to_get: GetRowMainTable):
    model_info = get_model_by_model_and_mix(model_number=to_get.model_number,
                                            mix=to_get.mix)
    if model_info is None:
        raise HTTPException(status_code=404, detail="Model&Mix not found")

    return {
        "status": "success",
        "data": model_info
    }

@main_table_router.post("/row")
def insert_row_main_table_router(to_insert: InsertRowMainTable):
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

@main_table_router.patch("/patch/desktop")
def patch_row_main_table_desktop_router(to_patch: PatchRowMainTable):
    patched_number = patch_desktop_row_main_table(**to_patch.model_dump())

    if patched_number == 0:
        raise HTTPException(status_code=404, detail="Patch row failed(model_number or mix not exists)")

    elif patched_number == 1:
        raise HTTPException(status_code=404, detail="Patch row failed(floor_valdition_error)")

    elif patched_number == 2 or patched_number == 3:
        raise HTTPException(status_code=404, detail="Patch row failed(no parameters field)")

    elif patched_number == 4:
        raise HTTPException(status_code=404, detail="Patch row failed(Integrity exception)")

    elif patched_number == 5:
        raise HTTPException(status_code=404, detail="Patch row failed(does not changed anything!)")

    return {
        "status": "success",
        "data": get_model_by_model_and_mix(model_number=to_patch.model_number,
                                           mix=to_patch.mix)
    }

@main_table_router.delete("/delete")
def delete_by_number_and_mix_router(to_delete: GetRowMainTable):
    deleted_number = delete_row_main_table(**to_delete.model_dump())

    if not deleted_number:
        raise HTTPException(status_code=404, detail="Delete row failed in main_table")

    return {
        "status": "success",
        "data": True
    }


#--------------------   MODIFY LOCATION    -----------------------

@main_table_router.put("/update")
def update_location_main_table_router(to_update: UpdateLocationMainTable):
    done = update_location_main_table(**to_update.model_dump())
    if done == 1:
        raise HTTPException(status_code=404, detail=f"Update row failed(not such model: {to_update.model_number} -{to_update.mix} ,in main_table!)")
    elif done == 2:
        raise HTTPException(status_code=404, detail=f"Update row failed(floor validation error {to_update.locating_floor} not in floors list)")
    elif done == 3:
        raise HTTPException(status_code=404, detail="Update row failed(Location already exists Add -Failed!)")
    elif done == 4:
        raise HTTPException(status_code=404, detail="Update row failed(Location does not exists Remove -Failed!)")
    elif done == 5:
        raise HTTPException(status_code=404, detail="Update row failed(nothing changed!)")

    return {
        "status": "success",
        "data": get_model_by_model_and_mix(model_number=to_update.model_number, mix=to_update.mix)
    }


#--------------------   MODIFY FLOOR     -----------------------

@main_table_router.delete("/floor")
def remove_floor_router(floor_str: Floor):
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

@main_table_router.post("/floor")
def add_floor_router(floor_str: Floor):
    added = add_floor(floor_str=floor_str.floor)
    if not added:
        raise HTTPException(status_code=404, detail="Floor already exists")

    return {
        "status": "success",
        "data": True
    }


#--------------------   EXPORT EXCEL  -----------------------

@main_table_router.get("/mix")
def export_main_table_to_excel():
    models_list = get_main_table_router()['data']

    if not models_list:
        raise HTTPException(
            status_code=404,
            detail="No models found in main_table"
        )

    models_df = pd.DataFrame(
        models_list,
        columns=[
            'model_number',
            'mix',
            'count',
            'floor',
            'locating_name',
            'locating_number'
        ]
    )

    map_dict = {'model_number': 'מספר דגם',
                'mix': 'מיקס',
                'count': 'כמות',
                'floor': 'קומה',
                'locating_name': 'שם איתור',
                'locating_number': 'מספר איתור'
                }

    models_df.rename(columns=map_dict, inplace=True)

    path = Path(__file__).resolve().parent
    file_path = path / 'inventory_count_export.xlsx'

    if file_path.exists():
        try:
            file_path.unlink()
        except Exception:
            print(f"Download Failed,\nFirst close the open window of this file, After try download again.")
            return None

    # Export DataFrame to Excel
    models_df.to_excel(file_path, index=False)

    workbook = load_workbook(file_path)
    worksheet = workbook.active

    # Center all cells horizontally and vertically
    for row in worksheet.iter_rows():
        for cell in row:
            cell.alignment = Alignment(
                horizontal='center',
                vertical='center'
            )

    # Right-to-left worksheet
    worksheet.sheet_view.rightToLeft = True

    workbook.save(file_path)
    workbook.close()
    print(f"Successfully exported {file_path}")
    return str(file_path)


create_main_table()
print(insert_row_main_table_router(to_insert=InsertRowMainTable(model_number='123456789',
                                                                mix='A',
                                                                count=12,
                                                                locating_data=Location(locating_name='A', locating_number=1,locating_floor='קומה 2'))))

print(get_main_table())

print(patch_row_main_table_desktop_router(to_patch=PatchRowMainTable(model_number='123456789',
                                                                          mix='A',
                                                                        mode='else',
                                                                          locating_data=Location(locating_name='C', locating_number=1,locating_floor='קומה 2')
                                                                            )))
print(get_main_table())

# print(update_location_main_table_router(to_update=UpdateLocationMainTable(model_number='123456789',
#                                                                           mix='A',
#                                                                           locating_name='B',
#                                                                           locating_number=3,
#                                                                           mode='add',
#                                                                           locating_floor='קומה 1')))

# print(update_location_main_table_router(to_update=UpdateLocationMainTable(model_number='123456789',
#                                                                           mix='A',
#                                                                           locating_name='B',
#                                                                           locating_number=3,
#                                                                           mode='remove',
#
#                                                                           locating_floor='ss')))
#print(get_main_table())


