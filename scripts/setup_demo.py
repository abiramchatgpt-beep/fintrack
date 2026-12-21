from pathlib import Path

from db.init_db import init_db
from ml.train import main as train_model
from pipeline.anomalies import detect_anomalies
from pipeline.categorise import categorise_all
from pipeline.importer import import_statement
from pipeline.rules import apply_rules

# Builds the whole demo from scratch: database, data, model, predictions, anomalies.
# Used on a fresh machine or a cloud server, where the database and model don't exist yet.

Path("ml/model_version.txt").unlink(missing_ok=True)
Path("data/fintrack.db").unlink(missing_ok=True)

init_db()
for code in ["A", "B", "C"]:
    import_statement(f"data/bank_{code.lower()}_statement.csv", code)
apply_rules()
train_model()
categorise_all(only_new=False)
import_statement("data/bank_a_december.csv", "A")
import_statement("data/bank_a_anomalies.csv", "A")
categorise_all(only_new=True)
detect_anomalies()
print("Demo ready. Run: streamlit run app.py")