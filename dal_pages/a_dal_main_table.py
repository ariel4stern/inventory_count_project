import sqlite3
from contextlib import contextmanager
from typing import Dict, Any, Iterator, List

DB_NAME = "deliveries_distribution.db"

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

def create_main_table(table_name:str):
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

def floor_validation(to_valid:str)->bool:
    return to_valid.lower().replace(" ","_") in ['גלריה','קומה_1','קומה_2','קומה_0','מחסן_ממול']

#def insert_auto_from_json(table_name:str)
def insert_row_main_table(model_number,mix,count,floor,locating_name,locating_number) -> bool | None:
    if not floor_validation(floor):
        print("floor is invalid")
        return None
    query='''
    INSERT INTO main_inventory_count (model_number,mix,count,floor,locating_name,locating_number)
    VALUES (?,?,?,?,?,?)'''
    with get_connection() as conn:
        cursor = conn.execute(query, (model_number,mix,count,floor,locating_name,locating_number))
        return cursor.rowcount > 0

def patch_row_main_table(model_number,mix,count,floor,locating_name,locating_number):
    if not model_number or not mix:
        print("model_number and mix required for patch main_table")
        return 0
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
    parameters.append(model_number,mix)

    with get_connection() as conn:
        conn.execute(query, parameters)
