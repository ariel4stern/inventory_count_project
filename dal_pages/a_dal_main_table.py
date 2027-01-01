import sqlite3
import json
from contextlib import contextmanager
from typing import Dict, Any, Iterator, List
from pathlib import Path
import pandas as pd


#--------------------   FLOORS    -----------------------

FLOORS = {"floors":['גלריה','קומה_1','קומה_2','קומה_0','מחסן_ממול']}

BASE_DIR = Path(__file__).resolve().parent
FLOORS_JSON_PATH = BASE_DIR / "a_floors_data.json"

def json_exists(json_path) -> bool:
    if Path(json_path).exists():
        return True
    return False
def create_floors_json(data:Dict[str,Any]) -> None:
    with open(FLOORS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
def get_floors_json()-> Dict[str,Any] | None:
    try:
        with open(FLOORS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data
    except FileNotFoundError as e:
        print("get_floor",str(e))
        return None
def add_floor(floor_str:str) -> bool | None:
    floor_str= " ".join(floor_str.split()).strip()
    if "_" in floor_str:
        floor_str = "".join(floor_str.split())
    else:
        floor_str = floor_str.replace(" ","_")

    floors_data = get_floors_json()

    if floors_data is None:
        create_floors_json(FLOORS)
        floors_data = get_floors_json()

    if floors_data is None:
        raise ValueError(f"{FLOORS_JSON_PATH} not found (Json Creation -Faild)")

    if floor_str in floors_data["floors"]:
        print("Floor already exists")
        return False

    floors_data["floors"].append(floor_str)

    with open(FLOORS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(floors_data, f, indent=4, ensure_ascii=False)

    return True
def remove_floor(floor_str:str) -> int:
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
def floor_validation(floor_valid:str) -> bool :
    floors_data = get_floors_json()
    if floors_data is None:
        create_floors_json(FLOORS)
        floors_data = get_floors_json()
    return floor_valid.lower().replace(" ","_") in floors_data['floors']

#--------------------   DATABASE INTERACTION    -----------------------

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
                locating_data TEXT NOT NULL DEFAULT '[]'
                )'''
    with get_connection() as conn:
        conn.execute(query)

def get_model_by_model_and_mix(model_number:str, mix:str) -> Dict[str, Any] | None:
    query = '''SELECT * FROM main_inventory_count WHERE model_number = ? and mix = ?;'''
    with get_connection() as conn:
        row = conn.execute(query, (model_number, mix)).fetchone()
        if not row:
            return None
        row_dict = dict(row)
        row_dict['locating_data'] = json.loads(row_dict['locating_data'])

        return row_dict
def get_main_table() -> List[Dict[str, Any]] | None:
    query = '''SELECT * FROM main_inventory_count;'''
    try:
        with get_connection() as conn:
            rows = conn.execute(query).fetchall()
            if not rows:
                return []

            result = []
            for row in rows:
                row=dict(row)
                row['locating_data'] = json.loads(row['locating_data'])
                result.append(row)

            return result

    except sqlite3.OperationalError as e:
        print(str(e))
        return None
def get_locating_data_df_by_model_mix(model_number:str,mix:str) -> pd.DataFrame:
    locating_data = get_model_by_model_and_mix(model_number,mix)['locating_data']
    floor_lst = [] ; name_lst = [] ; number_lst = []
    for i in range(len(locating_data)):
        floor_lst.append(locating_data[i]['locating_floor'])
        name_lst.append(locating_data[i]['locating_name'])
        number_lst.append(locating_data[i]['locating_number'])
    result = pd.DataFrame({
        'floor_lst': floor_lst,
        'name_lst': name_lst,
        'number_lst': number_lst
    },columns=['floor_lst','name_lst','number_lst'])
    return result

def model_and_mix_existing(model_valid:str,mix_valid:str) -> bool:
    return isinstance(get_model_by_model_and_mix(model_valid,mix_valid),dict)

def insert_row_main_table(model_number,mix,count,locating_data) -> int | None:
    if not floor_validation(locating_data["locating_floor"]):
        print("floor is invalid")
        return None

    query='''
    INSERT INTO main_inventory_count (model_number,mix,count,locating_data)
    VALUES (?,?,?,?)'''

    first_location = [{
        'locating_floor': locating_data['locating_floor'],
        'locating_name': locating_data['locating_name'],
        'locating_number': locating_data['locating_number'] if locating_data['locating_number'] is not None else 404,
    }]

    locating_data_json = json.dumps(first_location)

    try:
        with get_connection() as conn:
            conn.execute(query, (model_number,mix,count,locating_data_json,))
            return True

    except sqlite3.IntegrityError as e:
        print(str(e))
        return 5

def patch_desktop_row_main_table(model_number,mix,count,locating_data,mode)->int:
    to_patch = get_model_by_model_and_mix(model_number,mix)
    if to_patch is None:
        return 0
    print(to_patch)
    if locating_data['locating_floor'] is not None:
        if not floor_validation(locating_data['locating_floor']):
            print("floor is invalid")
            return 1

    if all(not x for x in [count, locating_data]):
        print("no parameters to patch main_table")
        return 2

    query='''UPDATE main_inventory_count SET'''
    parameters = []

    if count is not None:
        if mode != "admin":
            query+=" count = count + ?,"
        else:
            query+=" count = ?,"
        parameters.append(count)

    if locating_data is not None:
        current_locs = to_patch['locating_data'].copy()
        print("current_locs:" ,current_locs)
        if locating_data not in current_locs:
            print("locating data not in current locating data")
            loc_dict = {
                'locating_floor': locating_data['locating_floor'],
                'locating_name': locating_data['locating_name'],
                'locating_number': locating_data['locating_number'] if locating_data[
                                                                           'locating_number'] is not None else 404,
            }
            current_locs.append(loc_dict)
            print("current_locs:",current_locs)
            query+=" locating_data = ?,"
            locating_data_js = json.dumps(current_locs)
            parameters.append(locating_data_js)

        else:
            if count is None:
                return 3
            print(f"locating data: {locating_data} already exists ,Patching the rest...")


    query= query.rstrip(", ") + " WHERE model_number = ? and mix = ?;"
    print(query,parameters)
    parameters.append(model_number);parameters.append(mix)
    try:
        with get_connection() as conn:
            conn.execute(query, parameters)

    except sqlite3.IntegrityError as e:
        print(str(e))
        return 4

    new_row = get_model_by_model_and_mix(model_number,mix)
    if new_row == to_patch:
        return 5

    return 6

def update_location_main_table(locating_name,locating_number,locating_floor,model_number,mix,mode):
    existing_model = get_model_by_model_and_mix(model_number,mix)
    if existing_model is None:
        return 1


    if not floor_validation(locating_floor):
        return 2
    loc_data = existing_model['locating_data']

    new_loc = {"locating_name":locating_name,
               "locating_number":locating_number,
               "locating_floor":locating_floor}

    if mode == "add":
        if new_loc not in loc_data:
            loc_data.append(new_loc)
        else:
            return 3

    elif mode == "remove":

        if new_loc not in loc_data:
            return 4

        loc_data.remove(new_loc)

    else:
        raise ValueError("mode must be 'add' or 'remove'")

    loc_data_json = json.dumps(loc_data)

    query='''UPDATE main_inventory_count SET locating_data = ? WHERE model_number = ? and mix = ?;'''
    with get_connection() as conn:
        conn.execute(
            query,
            (loc_data_json, model_number, mix)
        )


    up_version = get_model_by_model_and_mix(model_number,mix)
    if up_version == existing_model:
        return 5

    return 6

def delete_row_main_table(model_number,mix) -> bool:
    query = '''DELETE FROM main_inventory_count WHERE model_number = ? and mix = ?;'''
    with get_connection() as conn:
        cursor = conn.execute(query, (model_number,mix))
        return cursor.rowcount > 0

