PRODUCER_DB_URL = "postgresql://admin:admin@localhost:5433/producer"
CONSUMER_DB_URL = "postgresql://admin:admin@localhost:5434/consumer"

TABLE_NAME = "users"

CSV_PATH = "csv_data/latest_export.csv"

CHECKPOINT_FILE = "checkpoints/last_sync.txt"

POLL_INTERVAL = 10