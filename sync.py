import time
import pandas as pd
from sqlalchemy import create_engine, text
from config import *

producer_engine = create_engine(PRODUCER_DB_URL)
consumer_engine = create_engine(CONSUMER_DB_URL)


def get_last_checkpoint():
    try:
        with open(CHECKPOINT_FILE, "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        print("last_sync not found")
        return "1970-01-01 00:00:00"


def save_checkpoint(timestamp):
    with open(CHECKPOINT_FILE, "w") as f:
        f.write(str(timestamp))


def fetch_incremental_data(last_checkpoint):

    query = text(f"""
        SELECT *
        FROM {TABLE_NAME}
        WHERE updated_at > :checkpoint
        ORDER BY updated_at ASC
    """)

    with producer_engine.connect() as conn:
        df = pd.read_sql(
            query,
            conn,
            params={"checkpoint": last_checkpoint}
        )

    return df


def export_to_csv(df):
    df.to_csv(CSV_PATH, index=False)


def load_to_consumer(df):

    if df.empty:
        return

    with consumer_engine.begin() as conn:

        for _, row in df.iterrows():

            upsert_query = text(f"""
                INSERT INTO {TABLE_NAME} (id, name, email, updated_at)
                VALUES (:id, :name, :email, :updated_at)

                ON CONFLICT (id)
                DO UPDATE SET
                    name = EXCLUDED.name,
                    email = EXCLUDED.email,
                    updated_at = EXCLUDED.updated_at
            """)

            conn.execute(
                upsert_query,
                {
                    "id": row["id"],
                    "name": row["name"],
                    "email": row["email"],
                    "updated_at": row["updated_at"]
                }
            )


def main():

    while True:

        try:

            last_checkpoint = get_last_checkpoint()

            print(f"Last checkpoint: {last_checkpoint}")

            df = fetch_incremental_data(last_checkpoint)

            if df.empty:
                print("No new data")
            else:

                print(f"Fetched {len(df)} rows")

                export_to_csv(df)

                load_to_consumer(df)

                latest_timestamp = df["updated_at"].max()

                save_checkpoint(latest_timestamp)

                print("Sync completed")

        except Exception as e:
            print(f"Error: {e}")

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()