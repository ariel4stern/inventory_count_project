from fastapi import FastAPI
from a_dal_main_table import create_main_table
from a_router_main_table import main_table_router

app = FastAPI()

create_main_table()

app.include_router(main_table_router)