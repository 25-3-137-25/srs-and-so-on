import os
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

CATALOG_URL = os.getenv("CATALOG_URL", "http://catalog:8000")
app = FastAPI()

class ItemIn(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    quantity: int = Field(ge=0)

async def forward(method, path, payload=None):
    async def forward(method, path, payload=None):
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.request(
                    method, CATALOG_URL + path, json=payload
                )
            return JSONResponse(
                status_code=response.status_code,
                content=response.json()
            )
        except httpx.TimeoutException:
            # Сервис жив, но не отвечает вовремя (проблема производительности)
            raise HTTPException(
                status_code=504,
                detail="Превышено время ожидания ответа от каталога"
            )
        except httpx.RequestError:
            # Сервис вообще недоступен (DNS, соединение сброшено, порт закрыт)
            raise HTTPException(
                status_code=503,
                detail="Сервис каталога недоступен"
            )
        except ValueError:
            # Сервис ответил, но это не JSON (ошибка сервера catalog)
            raise HTTPException(
                status_code=502,
                detail="Некорректный ответ от сервиса каталога"
            )

@app.get("/healthz")
def healthz():
    return {"status": "ok"}

@app.get("/api/items")
async def items():
    return await forward("GET", "/items")

@app.post("/api/items")
async def add_item(item: ItemIn):
    return await forward("POST", "/items", item.model_dump())

@app.patch("/api/items/{item_id}")
async def update_item(item_id: int, item: ItemIn):
    return await forward("PATCH", f"/items/{item_id}", item.model_dump())




@app.get("/api/items/filter")
async def filter_items(min_quantity: int = 0):
    return await forward("GET", f"/items/filter?min_quantity={min_quantity}")



@app.get("/api/items/filter")
async def filter_items(min_quantity: int = 0):
    return await forward("GET", f"/items/filter?min_quantity={min_quantity}")

@app.get("/api/status")
async def status():
    result = {"gateway": "ok"}
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(CATALOG_URL + "/healthz")
            result["catalog"] = "ok" if resp.status_code == 200 else "error"
    except Exception:
        result["catalog"] = "unreachable"
    return result


















