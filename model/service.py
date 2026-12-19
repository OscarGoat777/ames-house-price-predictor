import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from house_prices import REPORT_PATH, TEST_YEAR, estimate_price, load_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model, app.state.neighborhoods = load_model()
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    app.state.model_info = {
        "neighborhoods": app.state.neighborhoods,
        "maxYearBuilt": TEST_YEAR,
        "dataStartYear": min(report["training_years"]),
        "dataEndYear": report["test_year"],
    }
    yield


app = FastAPI(title="Ames Housing Model", lifespan=lifespan)


class HousingInput(BaseModel):
    neighborhood: str = Field(min_length=1)
    areaM2: float = Field(gt=0, allow_inf_nan=False)
    yearBuilt: int = Field(ge=1, le=TEST_YEAR)


@app.get("/model-info")
def model_info(request: Request):
    return request.app.state.model_info


@app.post("/predict")
def predict(house: HousingInput, request: Request):
    try:
        total, unit = estimate_price(
            request.app.state.model, request.app.state.neighborhoods,
            house.neighborhood, house.areaM2, house.yearBuilt,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return {"totalUsd": total, "unitUsdPerM2": unit}
