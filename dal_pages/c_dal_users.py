import sqlite3
from contextlib import contextmanager
from typing import Iterator,List,Dict,Any
from passlib.context import CryptContext
import hashlib


DB_NAME = "inventory_counting.db"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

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

def hash_password(password: str) -> str:
    # Step 1: hash with SHA256 (no length limit)
    sha_password = hashlib.sha256(password.encode()).hexdigest()

    # Step 2: bcrypt the result
    return pwd_context.hash(sha_password)
def verify_password(plain_password:str, hashed_password:str)->bool:
    # First try bcrypt verification (for properly hashed passwords)
    plain_hashed_password = hashlib.sha256(plain_password.encode()).hexdigest()
    if pwd_context.verify(plain_hashed_password, hashed_password):
        return True

    # For backward compatibility, check if stored password is plain text
    # This is for existing accounts that were created before hashing was implemented
    if plain_password == hashed_password:
        return True

    return False

def create_table_users():
    query = """
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """

    with get_connection() as conn:
        conn.execute(query)
def drop_table_users():
    query = """
    DROP TABLE IF EXISTS users
    """
    with get_connection() as conn:
        conn.execute(query)

def get_table_users() -> List[Dict[str,Any]]| None :
    query = """
    SELECT user_id,user_name,created_at FROM users ORDER BY id
    """
    try:
        with get_connection() as conn:
            rows = conn.execute(query).fetchall()
            if not rows:
                return []
            return [dict(row) for row in rows]

    except sqlite3.OperationalError as e:
        print(str(e))
        return None
def get_user_by_id(user_id: int) -> Dict[str,Any] | int :
    query = """
    SELECT id,user_name,created_at
    FROM users
    WHERE id = ?
    """
    try:
        with get_connection() as conn:
            row = conn.execute(query,(user_id,)).fetchone()
            if row is None:
                return 0

            return dict(row)

    except sqlite3.OperationalError as e:
        print(str(e))
        return 1
def get_user_by_id_with_password(user_id:int) -> Dict[str,Any] | int:
    query = """
        SELECT user_id,user_name,password,created_at
        FROM users
        WHERE id = ?
        """
    try:
        with get_connection() as conn:
            row = conn.execute(query, (user_id,)).fetchone()
            if row is None:
                return 0

            return dict(row)

    except sqlite3.OperationalError as e:
        print(str(e))
        return 1
def get_user_by_user_name(user_name:str) -> Dict[str,Any] | int :
    query = """
    SELECT user_id,user_name,created_at
    FROM users
    WHERE user_name = ?
    """

    try:
        with get_connection() as conn:
            row = conn.execute(query ,(user_name,)).fetchone()
            if row is None:
                return 0

            return dict(row)

    except sqlite3.OperationalError as e:
        print(str(e))
        return 1

def get_password_by_id(user_id: int) -> str | int :
    query = '''
    SELECT password FROM users WHERE id = ? 
    '''
    try:
        with get_connection() as conn:
            row = conn.execute(query,(user_id,)).fetchone()
            if row is None:
                return 1

            return row[0]

    except sqlite3.OperationalError as e:
        print(str(e))
        return 2
def get_all_users_ids_names() -> List[Dict[str,Any]] | None :
    query = """
    SELECT user_id,user_name FROM users 
    """
    try:
        with get_connection() as conn:
            rows = conn.execute(query).fetchall()
            if not rows:
                return []
            return [dict(row) for row in rows]
    except sqlite3.OperationalError as e:
        print(str(e))
        return None

def login_user(user_id: int, password: str) -> Dict[str,Any] | int | None:
    existing_password = get_password_by_id(user_id)
    if not isinstance(existing_password,str):
        return 0

    user = get_user_by_id(user_id)
    if verify_password(password,existing_password):
        # Return user data without password
        return user

    return 1

def insert_user_name_password(user_name, password)->Dict[str,Any] | None|int:
    query = """
    INSERT INTO users (user_name, password)
    VALUES (?, ?,)
    """
    hashed_password = hash_password(password)

    try:
        with get_connection() as conn:
            cursor = conn.execute(query, (user_name, hashed_password,))
            return cursor.rowcount > 0


    except sqlite3.IntegrityError as e:
        print(str(e))
        return None

def update_user_name_password_by_id(user_id, user_name, password)-> int:
    updating_user = get_user_by_id(user_id)
    if not isinstance(updating_user,dict):
        return 0

    query = """
    UPDATE users 
    SET user_name = ?, password = ?
    WHERE user_id = ?
    """

    hashed_password = hash_password(password)

    try:
        with get_connection() as conn:
            cursor = conn.execute(query, (user_name,hashed_password,user_id))
            if cursor.rowcount == 0:
                return 1


    except sqlite3.IntegrityError as e:
        print(str(e))
        return 2

    return 3

def patch_user_by_id(user_id, user_name, password)->int:
    user = get_user_by_id(user_id)

    if isinstance(user,int):
        return 0

    if all(not x for x in [user_name,password]):
        return 1

    query = """UPDATE users SET """
    parameters = []

    if user_name is not None:
        query += "user_name = ?, "
        parameters.append(user_name)

    if password is not None:
        query += "password = ? "
        hashed_password = hash_password(password)
        parameters.append(hashed_password)

    query = query.rstrip(", ") + " WHERE id = ?"
    parameters.append(user_id)

    try:
        with get_connection() as conn:
            conn.execute(query, parameters)


    except sqlite3.IntegrityError:
        print("user_name or email already exists")
        return 2

    new_user = get_user_by_id_with_password(user_id)

    return 4

def delete_user_by_id(user_id: int) -> int:
    existing_user = get_user_by_id(user_id)
    if not isinstance(existing_user,dict):
        return 0

    try:
        with get_connection() as conn:
            cursor = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            if cursor.rowcount == 0:
                return 1

    except sqlite3.OperationalError as e:
        print(str(e))
        return 2

    return 3


