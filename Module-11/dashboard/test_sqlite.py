
from services.prediction_store import (
    add_predictions,
    get_prediction_history,
    get_connection
)

test_record = {
    "record_index": 0,
    "prediction": 1,
    "label": "Attack",
    "attack_probability": 0.9,
    "normal_probability": 0.1,
    "threshold": 0.4,
    "status": "Threat detected"
}

# Insert one test record
add_predictions([test_record], source_file="SQLite_Test")

# Verify insertion
history = get_prediction_history()
test_records = [
    record for record in history
    if record["source_file"] == "SQLite_Test"
]

print("Test records inserted:", len(test_records))

# Remove the temporary test record
with get_connection() as connection:
    connection.execute(
        "DELETE FROM predictions WHERE source_file = ?",
        ("SQLite_Test",)
    )

print("Temporary test record cleaned up.")
