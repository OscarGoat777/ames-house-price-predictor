import argparse
import json
import math
from pathlib import Path

import pandas as pd
from catboost import CatBoostRegressor
from sklearn.metrics import mean_absolute_error, median_absolute_error


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "ames-housing.tsv"
MODEL_PATH = ROOT / "artifacts" / "ames-catboost.cbm"
REPORT_PATH = ROOT / "artifacts" / "ames-metrics.json"
TEST_YEAR = 2010
SQFT_TO_SQM = 0.09290304
FEATURES = ["neighborhood", "area_m2", "year_built"]
TARGET = "sale_price_usd"


def train(data_path):
    sales = pd.read_csv(data_path, sep="\t").rename(
        columns={
            "Neighborhood": "neighborhood",
            "Year Built": "year_built",
            "Yr Sold": "sale_year",
            "SalePrice": TARGET,
        }
    )
    source_count = len(sales)
    sales["area_m2"] = sales["Gr Liv Area"] * SQFT_TO_SQM
    # Match the estimate to ordinary sales and use only facts known before sale.
    sales = sales.loc[sales["Sale Condition"] == "Normal"].dropna(
        subset=[*FEATURES, "sale_year", TARGET]
    )
    sales = sales.loc[
        (sales["area_m2"] > 0)
        & (sales[TARGET] > 0)
        & (sales["year_built"] <= sales["sale_year"])
    ]
    fit = sales.loc[sales["sale_year"] < TEST_YEAR - 1]
    validation = sales.loc[sales["sale_year"] == TEST_YEAR - 1]
    training = sales.loc[sales["sale_year"] < TEST_YEAR]
    test = sales.loc[sales["sale_year"] == TEST_YEAR]
    if any(part.empty for part in (fit, validation, test)):
        raise ValueError("Expected sales before 2009 and in both 2009 and 2010.")

    params = dict(
        depth=5,
        learning_rate=0.05,
        loss_function="MAE",
        cat_features=["neighborhood"],
        random_seed=42,
        thread_count=2,
        verbose=False,
        allow_writing_files=False,
    )
    candidate = CatBoostRegressor(iterations=1200, **params)
    candidate.fit(
        fit[FEATURES], fit[TARGET],
        eval_set=(validation[FEATURES], validation[TARGET]),
        early_stopping_rounds=100,
    )
    neighborhoods = sorted(training["neighborhood"].unique())
    model = CatBoostRegressor(
        iterations=candidate.tree_count_,
        metadata={"neighborhoods": json.dumps(neighborhoods)},
        **params,
    )
    model.fit(training[FEATURES], training[TARGET])

    training_unit_prices = training[TARGET] / training["area_m2"]
    neighborhood_medians = training_unit_prices.groupby(training["neighborhood"]).median()
    baseline = (
        test["neighborhood"].map(neighborhood_medians).fillna(training_unit_prices.median())
        * test["area_m2"]
    )
    predictions = model.predict(test[FEATURES])
    report = {
        "dataset": "Ames Housing",
        "currency": "USD",
        "source_rows": source_count,
        "eligible_rows": len(sales),
        "training_years": [int(year) for year in sorted(training["sale_year"].unique())],
        "validation_year": TEST_YEAR - 1,
        "test_year": TEST_YEAR,
        "training_rows": len(training),
        "validation_rows": len(validation),
        "test_rows": len(test),
        "iterations": model.tree_count_,
        "features": FEATURES,
        "neighborhoods": neighborhoods,
        "baseline_mae_usd": round(mean_absolute_error(test[TARGET], baseline), 2),
        "model_mae_usd": round(mean_absolute_error(test[TARGET], predictions), 2),
        "model_median_absolute_error_usd": round(median_absolute_error(test[TARGET], predictions), 2),
    }
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    model.save_model(str(MODEL_PATH))
    report_json = json.dumps(report, indent=2)
    REPORT_PATH.write_text(report_json + "\n", encoding="utf-8")
    print(report_json)


def load_model():
    model = CatBoostRegressor()
    model.load_model(str(MODEL_PATH))
    return model, json.loads(model.get_metadata()["neighborhoods"])


def estimate_price(model, neighborhoods, neighborhood, area_m2, year_built):
    if neighborhood not in neighborhoods:
        raise ValueError(f"Unknown Ames neighborhood. Choose from: {', '.join(neighborhoods)}")
    if not math.isfinite(area_m2) or area_m2 <= 0:
        raise ValueError("Above-ground living area must be a positive number.")
    if not 1 <= year_built <= TEST_YEAR:
        raise ValueError(f"Year built must be between 1 and {TEST_YEAR} for this historical model.")
    house = pd.DataFrame([[neighborhood, area_m2, year_built]], columns=FEATURES)
    price = float(model.predict(house, thread_count=1)[0])
    unit_price = price / area_m2
    if not math.isfinite(unit_price):
        raise ValueError("Area is too small to compute a finite unit price.")
    return round(price, 2), round(unit_price, 2)


def predict(args):
    model, neighborhoods = load_model()
    total, unit = estimate_price(model, neighborhoods, args.neighborhood, args.area_m2, args.year_built)
    print(json.dumps({
        "estimated_price_usd": total,
        "estimated_usd_per_m2": unit,
    }, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Train or run the historical Ames house price model.")
    commands = parser.add_subparsers(dest="command", required=True)
    training = commands.add_parser("train")
    training.add_argument("--data", type=Path, default=DATA_PATH)
    estimate = commands.add_parser("predict")
    estimate.add_argument("--neighborhood", required=True)
    estimate.add_argument("--area-m2", required=True, type=float)
    estimate.add_argument("--year-built", required=True, type=int)
    args = parser.parse_args()
    if args.command == "train":
        train(args.data)
    else:
        try:
            predict(args)
        except ValueError as error:
            parser.error(str(error))


if __name__ == "__main__":
    main()
