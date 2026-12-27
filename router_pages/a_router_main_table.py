from typing import Optional
import sqlite3

import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field