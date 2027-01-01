from typing import Optional
from fastapi import APIRouter,HTTPException, status,Depends
from pydantic import BaseModel, Field
from auth import create_access_token ,get_current_user

from dal_pages.c_dal_users import (
    get_table_users,
    get_user_by_id,
    get_user_by_id_with_password,
    get_password_by_id,
    get_all_users_ids_names,
    get_user_by_user_name,
    insert_user_name_password,
    update_user_name_password_by_id,
    patch_user_by_id,
    delete_user_by_id,
    login_user,

)


users_router = APIRouter(
    tags=["users"],
    prefix="/users",
)


class UserName(BaseModel):
    user_name: str = Field(..., min_length=1, max_length=50)

class UserNamePassword(BaseModel):
    user_name: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=4, max_length=100)

class UserUpdatePatch(BaseModel):
    user_id: int = Field(..., ge=0)
    user_name: Optional[str] = Field(None, min_length=1, max_length=50)
    password: Optional[str] = Field(None, min_length=1, max_length=100)


@users_router.get("")
def get_table_users_router():
    table = get_table_users()
    if table is None:
        raise HTTPException(status_code=404, detail="User not found")
    return {"status" : "success",
            "data: ": table}

@users_router.get("/id/{user_id}")
def get_user_by_id(user_id: int):
    user = get_user_by_id(user_id)
    if user == 0:
        raise HTTPException(status_code=404, detail="User not found(id found but user not)")

    elif user == 1:
        raise HTTPException(status_code=404, detail="User not found(DataBase error)")

    return {"status": "success",
            "data": user}

@users_router.get("/name")
def get_user_by_username_router(user_name:UserName):
    user = get_user_by_user_name(**user_name.model_dump())
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return {"User: ": user}


@users_router.post("/in")                  #ON USE IN WEB
def insert_user_router(user: UserNamePassword):
    new_user = insert_user_name_password(user_name=user.user_name,
                                        password= user.password)

    if new_user is None:
        raise HTTPException(status_code=404,
                            detail="Username or email already exists")

    if not new_user:
        raise HTTPException(status_code=404,
                            detail="User creation failed")

    return {"message": "success",
            "data": new_user}

@users_router.put("/up/{user_id}")
def update_user_name_password_router(user_id:int, user: UserNamePassword,current_user = Depends(get_current_user)):
    updated_user = update_user_name_password_by_id(user_id = user_id,
                                         user_name=user.user_name,
                                         password=user.password)

    if updated_user == 0 :
        raise HTTPException(status_code=404,detail="User not found")
    elif updated_user == 1:
        raise HTTPException(status_code=404,detail="User Failed during update")
    elif updated_user == 2:
        raise HTTPException(status_code=404,detail=f"User Failed during update(exception,user_name:{user.user_name} already exists)")


    return {"status": "success",
            "data": get_user_by_id(user_id=user_id)}

@users_router.patch("/patch/{user_id}")
def patch_user(user_id:int, patched_user:UserUpdatePatch,current_user = Depends(get_current_user)):
    old_name = current_user["user_name"]
    new_name = patched_user.user_name

    patched_user = patch_user_by_id(user_id = user_id,
                                    user_name=new_name,
                                    password=patched_user.password)

    if patched_user == 0:
        raise HTTPException(status_code=404,detail="User not found")
    elif patched_user == 1:
        raise HTTPException(status_code=404,detail="User Failed during update(parameters not filled as well)")
    elif patched_user == 2:
        raise HTTPException(status_code=404,detail="User Failed during update()")
    elif patched_user == 3:
        raise HTTPException(status_code=404,detail="User Failed during update")

    m = dm_get_model_by_model_name(user_name=old_name, db_name = DB_NAME_MODELS)

    if new_name is not None and m is not None and old_name != new_name:
        db_up_model = dm_change_model_name(old_model_name=old_name,new_model_name=new_name,db_name=DB_NAME_MODELS)

        if db_up_model is None:
            raise HTTPException(status_code=404,detail="Model not found")

        file_up_model = change_model_name_file(old_model_name=old_name,new_model_name=new_name)

        if not file_up_model:
            raise HTTPException(status_code=404,detail="Model not found")

        return {"Status": "Success",
                "Patched user: ": updated_user,
                "new model: ": db_up_model}

    return {"Status": "Success",
            "Patched user: ": updated_user}

@router.delete("/users/del/{user_id}")
def delete_user(user_id: int,current_user = Depends(get_current_user)):

    deleted_user = dau.du_delete_user(user_id = user_id,db_name = DB_NAME_USERS)

    if deleted_user is None:
        raise HTTPException(status_code=404,detail="User not found")

    return {"message": "User deleted Successfully",
            "user": deleted_user}

@router.post("/users/login")              #ON USE IN WEB
def login(login_data: LoginRequest):
    is_valid = dau.du_login_user(login_data.user_name,
                                    login_data.password,DB_NAME_USERS)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    access_token = create_access_token(login_data.user_name)

    return {
        "Status" : "Success",
        "access_token": access_token,
        "token_type": "bearer"
    }

@router.post("/users/buy_coins")         #ON USE IN WEB
def buy_coins(credit:Credit,current_user=Depends(get_current_user)):
    if not cd.c_fronted_digits(credit.front_digits):
        raise HTTPException(status_code=400,detail="Front Digits not allowed (16 numbers only)")

    if not cd.c_expired_digits(credit.expire_digits):
        raise HTTPException(status_code=400,detail="Expired Digits not allowed(format: 11.11 | 11/11 )")

    if not cd.c_back_digits(credit.back_digits):
        raise HTTPException(status_code=400,detail="Back Digits not allowed (3 numbers only)")

    n_coins = dau.du_decrease_coins(current_user["user_name"],DB_NAME_USERS)

    if n_coins is None:
        raise HTTPException(status_code=500,detail="DataBase Error")

    return {"message": f"10 coins decreased successfully, coins left: {n_coins}"}

@router.delete("/users/tables/recreate")
def recreate_table(current_user = Depends(get_current_user)):
    re = dau.du_recreate_table_users(DB_NAME_USERS)
    if not re:
        raise HTTPException(status_code=500,detail="Database Error")
    return {"message": "Table recreated and set successfully"}



