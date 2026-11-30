from fastapi import FastAPI
from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
# from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware

from backend_workpal.core.config import settings
from backend_workpal.api.v1.api import api_router
from backend_workpal.api.v1.salud import router as salud_router


origins = [
    settings.FRONTEND_URL,
    settings.FRONTEND_IP_URL
]

app = FastAPI(separate_input_output_schemas=False)

app.include_router(api_router)
app.include_router(salud_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(IntegrityError)
def integrity_error_handler(request: Request, exc: IntegrityError):
    return JSONResponse(status_code=409, content={"detail": "Dato repetido o referencia inexistente"})
