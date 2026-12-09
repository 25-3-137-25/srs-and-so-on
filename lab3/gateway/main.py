import logging
import os
import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("gateway")

CATALOG_URL = os.getenv("CATALOG_URL", "http://catalog:8000")
REQUEST_TIMEOUT = 5.0

app = FastAPI()


class ItemIn(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    quantity: int = Field(ge=0)


class ItemPatch(BaseModel):
    quantity: int = Field(ge=0)


async def forward(method: str, path: str, payload=None, params=None):
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.request(
                method, CATALOG_URL + path, json=payload, params=params
            )
        content = response.json()
        return JSONResponse(status_code=response.status_code, content=content)
    except httpx.TimeoutException:
        logger.error("Тайм-аут при обращении к сервису каталога: %s %s", method, path)
        raise HTTPException(
            status_code=503,
            detail="Сервис каталога не ответил вовремя. Повторите запрос позже.",
        )
    except httpx.RequestError:
        logger.error("Сбой соединения с сервисом каталога: %s %s", method, path)
        raise HTTPException(
            status_code=503,
            detail="Сервис каталога временно недоступен. Повторите запрос позже.",
        )
    except ValueError:
        logger.error("Некорректный JSON-ответ от сервиса каталога: %s %s", method, path)
        raise HTTPException(
            status_code=502,
            detail="Получен некорректный ответ от внутреннего сервиса.",
        )


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/api/status")
async def service_status():
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.get(f"{CATALOG_URL}/healthz")
        if response.status_code == 200:
            return {
                "status": "ok",
                "gateway": "ok",
                "catalog": "ok",
                "database": "ok",
            }
        logger.warning("Нештатный код от catalog/healthz: %s", response.status_code)
        return JSONResponse(
            status_code=503,
            content={
                "status": "degraded",
                "gateway": "ok",
                "catalog": "unavailable",
                "database": "unknown",
            },
        )
    except (httpx.TimeoutException, httpx.RequestError):
        logger.error("Проверка /api/status: сервис catalog недоступен")
        return JSONResponse(
            status_code=503,
            content={
                "status": "degraded",
                "gateway": "ok",
                "catalog": "unavailable",
                "database": "unknown",
            },
        )


@app.get("/api/items")
async def items(min_quantity: int | None = Query(default=None, ge=0)):
    params = {"min_quantity": min_quantity} if min_quantity is not None else None
    return await forward("GET", "/items", params=params)


@app.post("/api/items")
async def add_item(item: ItemIn):
    return await forward("POST", "/items", payload=item.model_dump())


@app.patch("/api/items/{item_id}")
async def patch_item(item_id: int, item: ItemPatch):
    return await forward("PATCH", f"/items/{item_id}", payload=item.model_dump())