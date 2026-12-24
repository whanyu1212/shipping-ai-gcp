"""Tests for rental data loading, Pandera schema validation, and preprocessing."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pandera.errors
import pytest

from rental_prediction.data import CSVLoader, DfSchema
from rental_prediction.preprocessor.data_preprocessor import DataPreprocessor
from rental_prediction.preprocessor.transformers.col_encoder import (
    ColEncoder,
    ColumnEncoderConfig,
)
from rental_prediction.preprocessor.transformers.column_pruner import ColumnPruner
from rental_prediction.preprocessor.transformers.garden_area_parser import (
    GardenAreaParser,
)

SAMPLE_CSV = Path(__file__).resolve().parents[1] / "data" / "rent_apartments.csv"


def _sample_valid_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "address": "123 Main St",
                "area": 85.5,
                "construction_year": 2010,
                "rooms": 3,
                "bedrooms": 2,
                "bathrooms": 1,
                "balcony": "yes",
                "storage": "yes",
                "parking": "yes",
                "furnished": "no",
                "garage": "no",
                "garden": "Present (50 m2)",
                "energy": "A+",
                "facilities": "Fiber",
                "zip": "1011AB",
                "neighborhood": "Centrum",
                "rent": 1850,
            },
            {
                "address": "456 Canal Rd",
                "area": 62.0,
                "construction_year": 1985,
                "rooms": 2,
                "bedrooms": 1,
                "bathrooms": 1,
                "balcony": "no",
                "storage": "no",
                "parking": "no",
                "furnished": "yes",
                "garage": "yes",
                "garden": "Not present",
                "energy": "C",
                "facilities": None,
                "zip": "1072CD",
                "neighborhood": "De Pijp",
                "rent": 1450,
            },
        ]
    )


def test_csv_loader_validates_sample_dataset():
    loader = CSVLoader(str(SAMPLE_CSV), validate=True)
    df = loader.load()

    assert len(df) > 0
    assert "rent" in df.columns
    assert (df["rent"] > 0).all()


def test_schema_rejects_invalid_garden_and_negative_area():
    bad_df = _sample_valid_dataframe()
    bad_df.loc[0, "area"] = -10.0

    with pytest.raises(pandera.errors.SchemaError):
        DfSchema.validate(bad_df)


def test_column_pruner_drops_non_feature_columns():
    df = _sample_valid_dataframe()
    pruned = ColumnPruner().process(df)

    for col in ["address", "energy", "facilities", "zip", "neighborhood"]:
        assert col not in pruned.columns
    assert "area" in pruned.columns


def test_garden_area_parser_extracts_numeric_area():
    df = pd.DataFrame({"garden": ["Not present", "Present (50 m2)", "Present (120 m²)"]})
    parsed = GardenAreaParser().process(df)

    assert parsed["garden"].tolist() == [0, 50, 120]


def test_col_encoder_raises_on_missing_column():
    encoder = ColEncoder(ColumnEncoderConfig())
    with pytest.raises(ValueError, match="Missing columns"):
        encoder.process(pd.DataFrame({"area": [80.0]}))


def test_full_preprocessor_chain_produces_numeric_features():
    df = _sample_valid_dataframe()
    processed = DataPreprocessor().process(df)

    assert "address" not in processed.columns
    assert processed["garden"].tolist() == [50, 0]
    for col in [
        "balcony_yes",
        "parking_yes",
        "furnished_yes",
        "garage_yes",
        "storage_yes",
    ]:
        assert col in processed.columns
