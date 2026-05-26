"""Processed dataset schema for Phase 1."""

RAW_COST_COLUMN = "approx_cost(for two people)"
RAW_LISTED_CITY_COLUMN = "listed_in(city)"

PROCESSED_COLUMNS = [
    "restaurant_id",
    "name",
    "address",
    "city_normalized",
    "location",
    "cost_for_two",
    "rate",
    "votes",
    "cuisines",
    "dish_liked",
    "rest_type",
    "online_order",
    "book_table",
    "url",
]

DATASET_ID = "ManikaSaini/zomato-restaurant-recommendation"
DEFAULT_OUTPUT_DIR = "data/processed"
DEFAULT_PARQUET_NAME = "restaurants.parquet"
DEFAULT_REPORT_NAME = "quality_report.json"
