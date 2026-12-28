import sqlite3
import json
from contextlib import contextmanager
from typing import Dict, Any, Iterator, List
from pathlib import Path

FLOORS = {"floors":['גלריה','קומה_1','קומה_2','קומה_0','מחסן_ממול']}

BASE_DIR = Path(__file__).resolve().parent
FLOORS_JSON_PATH = BASE_DIR / "a_floors_data.json"

def json_exists(json_path):
    if Path(json_path).exists():
        return True
    return False
def create_floors_json(data:Dict[str,Any]):
    with open(FLOORS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
def get_floors_json():
    try:
        with open(FLOORS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data
    except FileNotFoundError as e:
        print("get_floor",str(e))
        return None
def add_floor(floor_str:str):
    floor_str= " ".join(floor_str.split()).strip()
    if "_" in floor_str:
        floor_str = "".join(floor_str.split())
    else:
        floor_str = floor_str.replace(" ","_")

    floors_data = get_floors_json()
    if floors_data is None:
        create_floors_json(FLOORS)
        floors_data = get_floors_json()

    if floor_str in floors_data["floors"]:
        print("Floor already exists")
        return False

    floors_data["floors"].append(floor_str)

    with open(FLOORS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(floors_data, f, indent=4, ensure_ascii=False)

    return True
def remove_floor(floor_str:str):
    floor_str = " ".join(floor_str.split()).strip()
    if "_" in floor_str:
        floor_str = "".join(floor_str.split())
    else:
        floor_str = floor_str.replace(" ", "_")

    floors_data = get_floors_json()
    if floors_data is None:
        print(f"{FLOORS_JSON_PATH} not found")
        return 1

    if floor_str not in floors_data["floors"]:
        print("Floor not found")
        return 2

    popped = floors_data["floors"].pop(floors_data["floors"].index(floor_str))
    if popped != floor_str:
        print("another floor popped")
        return 3

    with open(FLOORS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(floors_data, f, indent=4, ensure_ascii=False)

    return 4

DB_NAME = "inventory_counting.db"

@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except sqlite3.OperationalError:
        conn.rollback()
        raise
    finally:
        conn.close()
def rows_exists(table_name:str) -> bool :
    query = f'''SELECT EXISTS(SELECT 1 FROM {table_name});'''
    with get_connection() as conn:
        cursor = conn.execute(query).fetchone()
        return bool(cursor[0])

def create_main_table():
    query = '''CREATE TABLE IF NOT EXISTS main_inventory_count (
                model_number TEXT NOT NULL,
                mix TEXT NOT NULL,
                count INTEGER NOT NULL,
                floor TEXT NOT NULL,
                locating_name TEXT NOT NULL,
                locating_number INTEGER NOT NULL        
                )'''
    with get_connection() as conn:
        conn.execute(query)
def get_model_by_model_and_mix(model_number:str, mix:str) -> Dict[str, Any] | None:
    query = '''SELECT * FROM main_inventory_count WHERE model_number = ? and mix = ?;'''
    with get_connection() as conn:
        row = conn.execute(query, (model_number, mix)).fetchone()
        if not row:
            return None
        return dict(row)
def get_main_table() -> List[Dict[str, Any]] | None:
    query = '''SELECT * FROM main_inventory_count;'''
    try:
        with get_connection() as conn:
            rows = conn.execute(query).fetchall()
            if not rows:
                return []
            return [dict(row) for row in rows]
    except sqlite3.OperationalError as e:
        print(str(e))
        return None

def floor_validation(floor_valid:str)->bool:
    floors_data = get_floors_json()
    if floors_data is None:
        create_floors_json(FLOORS)
        floors_data = get_floors_json()
    return floor_valid.lower().replace(" ","_") in floors_data['floors']
def model_and_mix_existing(model_valid:str,mix_valid:str) -> bool:
    return isinstance(get_model_by_model_and_mix(model_valid,mix_valid),dict)

def insert_row_main_table(model_number,mix,count,floor,locating_name,locating_number) -> int | None:
    if not floor_validation(floor):
        print("floor is invalid")
        return None
    query='''
    INSERT INTO main_inventory_count (model_number,mix,count,floor,locating_name,locating_number)
    VALUES (?,?,?,?,?,?)'''
    try:
        with get_connection() as conn:
            conn.execute(query, (model_number,mix,count,floor,locating_name,locating_number))
            return True

    except sqlite3.IntegrityError as e:
        print(str(e))
        return 5

def patch_row_main_table(model_number,mix,count,floor,locating_name,locating_number)->int:
    if not floor_validation(floor):
        print("floor is invalid")
        return 4
    if all(not x for x in [count, floor, locating_name, locating_number]):
        print("no parameters to patch main_table")
        return 1
    query='''UPDATE main_inventory_count SET'''
    parameters = []
    if count is not None:
        query+=" count = ?,"
        parameters.append(count)
    if floor is not None:
        query+=" floor = ?,"
        parameters.append(floor)
    if locating_name is not None:
        query+=" locating_name = ?,"
        parameters.append(locating_name)
    if locating_number is not None:
        query+=" locating_number = ?,"
        parameters.append(locating_number)

    query= query.rstrip(", ") + " WHERE model_number = ? and mix = ?;"
    parameters.append(model_number);parameters.append(mix)
    try:
        with get_connection() as conn:
            cursor = conn.execute(query, parameters)
            if cursor.rowcount == 0:
                return 2
    except sqlite3.IntegrityError as e:
        print(str(e))
        return 3

    return 5

def delete_row_main_table(model_number,mix) -> bool:
    query = '''DELETE FROM main_inventory_count WHERE model_number = ? and mix = ?;'''
    with get_connection() as conn:
        cursor = conn.execute(query, (model_number,mix))
        return cursor.rowcount > 0

