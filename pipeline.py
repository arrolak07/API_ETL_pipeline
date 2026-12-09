
import os           # Access environment variables such as database credentials
import json         # Save the original API response in JSON format
import logging      # Record errors when the pipeline fails
import requests     # library used to communicate with external APIs
import pandas as pd # Clean and transform tabular data

from pathlib import Path # Helps us work with file and folder paths.
from datetime import datetime, timezone # datetime: Helps us generate the extraction timestamp, timezone: Allows us to use UTC-aware timestamps.

from dotenv import load_dotenv # loads the database credentials from the .env file
from sqlalchemy import create_engine, URL, text

# API Class
class APIPipeline:

    # Initializing the pipeline
    def __init__(self):
        # API configuration
        self.api_url = "https://jsonplaceholder.typicode.com/posts"

        # Project directory
        self.base_dir = Path(__file__).resolve().parent

        # Data directories
        self.raw_dir = self.base_dir / "data" / "raw"
        self.processed_dir = self.base_dir / "data" / "processed"

        # Create directories if they do not exist
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)

        # Load environment variables
        load_dotenv(self.base_dir / ".env")

        # Database configuration
        required_variables = [
            "DB_USER",
            "DB_PASSWORD",
            "DB_HOST",
            "DB_NAME"
        ]
        missing_variables = [
            variable for variable in required_variables
            if not os.getenv(variable)
        ]
        if missing_variables:
            raise ValueError(
                f"Missing database settings: {missing_variables}"
            )
        self.db_url = URL.create(
            drivername="postgresql+psycopg2",
            username=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", "5433")),
            database=os.getenv("DB_NAME")
        )
        # Create SQLAlchemy engine
        self.engine = create_engine(
            self.db_url,
            pool_pre_ping=True  # checks that a pooled connection is still alive before using it
        )
        print("API Pipeline initialized successfully")

    # Extracting data from API
    def extract_data(self):

        print("\nStarting data extraction...")
        response = requests.get(
            self.api_url,
            timeout=30
        )
        response.raise_for_status()
        data = response.json()

        if not isinstance(data, list):    # isinstance(): checks whether a variable belongs to a particular data type
            raise ValueError("API response must be a list")

        print("Data extracted successfully")
        print("Total records extracted:", len(data))

        # Save original API response
        raw_file = self.raw_dir / "posts.json"

        with open(raw_file, "w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False
            )
        print("Raw JSON saved successfully")
        return data

    # Validating the Data
    def validate_data(self, data):
        print("\nStarting data validation...")
        if not data:
            raise ValueError("API returned empty data")
        required_columns = [
            "userId",
            "id",
            "title",
            "body"
        ]
        for index, record in enumerate(data):
            if not isinstance(record, dict):
                raise ValueError(
                    f"Record {index} is not a dictionary"
                )
            for column in required_columns:
                if column not in record:
                    raise ValueError(
                        f"Missing column: {column} "
                        f"in record {index}"
                    )
        print("All required fields are available")
        print("Validation completed successfully")
        return data

    # Clean Data
    def clean_data(self, data):
        print("\nStarting data cleaning...")
        # Convert list of dictionaries into DataFrame
        df = pd.DataFrame(data)
        initial_count = len(df)
        # Rename API column
        df = df.rename(
            columns={
                "userId": "user_id"
            }
        )
        # Convert IDs into numeric values
        df["id"] = pd.to_numeric(
            df["id"],
            errors="coerce"
        )
        df["user_id"] = pd.to_numeric(
            df["user_id"],
            errors="coerce"
        )
        # Convert text columns
        df["title"] = df["title"].astype("string").str.strip()
        df["body"] = df["body"].astype("string").str.strip()
        # Remove missing values
        df = df.dropna(
            subset=[
                "id",
                "user_id",
                "title",
                "body"
            ]
        )
        # Remove empty text
        df = df[
            (df["title"] != "") &
            (df["body"] != "")
        ]
        # Remove non-integer IDs
        df = df[
            (df["id"] % 1 == 0) &
            (df["user_id"] % 1 == 0)
        ]
        # Remove invalid IDs
        df = df[
            (df["id"] > 0) &
            (df["user_id"] > 0)
        ]
        # Remove duplicate posts
        df = df.drop_duplicates(
            subset=["id"],
            keep="first"
        )
        # Convert IDs to integers
        df["id"] = df["id"].astype(int)
        df["user_id"] = df["user_id"].astype(int)
        cleaned_count = len(df)

        print("Original records:", initial_count)
        print("Cleaned records:", cleaned_count)
        print("Removed records:", initial_count - cleaned_count)

        return df

    # TRANSFORM DATA
    def transform_data(self, df):

        print("\nStarting data transformation...")

        df = df.copy()
        # Create title length
        df["title_length"] = df["title"].str.len()

        # Create body word count
        df["body_word_count"] = (
            df["body"].str.split().str.len()
        )
        # Add extraction timestamp
        extraction_time = datetime.now(timezone.utc)
        df["extracted_at"] = extraction_time

        # Arrange final columns
        df = df[
            [
                "id",
                "user_id",
                "title",
                "body",
                "title_length",
                "body_word_count",
                "extracted_at"
            ]
        ]

        print("Transformation completed successfully")
        print("Final records:", len(df))

        # Save processed data as CSV
        csv_file = self.processed_dir / "posts_clean.csv"
        df.to_csv(
            csv_file,
            index=False
        )
        print("Processed CSV saved successfully")
        return df
    # -------------------------------------------------
    # STEP 7: LOAD DATA INTO POSTGRESQL
    # -------------------------------------------------

    def load_data(self, df):
        print("\nStarting database loading...")

        if df.empty:
            print("No valid records to load")
            return

        insert_query = text("""
            INSERT INTO posts (
                id,
                user_id,
                title,
                body,
                title_length,
                body_word_count,
                extracted_at
            )
            VALUES (
                :id,
                :user_id,
                :title,
                :body,
                :title_length,
                :body_word_count,
                :extracted_at
            )
            ON CONFLICT (id)
            DO UPDATE SET
                user_id = EXCLUDED.user_id,
                title = EXCLUDED.title,
                body = EXCLUDED.body,
                title_length = EXCLUDED.title_length,
                body_word_count = EXCLUDED.body_word_count,
                extracted_at = EXCLUDED.extracted_at
        """)

        # Convert DataFrame into list of dictionaries
        records = df.to_dict(
            orient="records"
        )

        # Execute database operation
        with self.engine.begin() as connection:

            connection.execute(
                insert_query,
                records
            )
        print("Data loaded into PostgreSQL successfully")
        print("Total records processed:", len(records))


    # -------------------------------------------------
    # STEP 8: RUN COMPLETE ETL PIPELINE
    # -------------------------------------------------

    def run(self):
        print("\n========== PIPELINE STARTED ==========\n")
        try:

            # Extract
            raw_data = self.extract_data()

            # Validate
            validated_data = self.validate_data(raw_data)

            # Clean
            cleaned_data = self.clean_data(validated_data)

            # Transform
            transformed_data = self.transform_data(cleaned_data)

            # Load
            self.load_data(transformed_data)

            print("\n========== PIPELINE COMPLETED SUCCESSFULLY ==========\n")

        except Exception as error:

            logging.exception("Pipeline execution failed: %s", error)

            raise


    # -------------------------------------------------
    # STEP 9: CLOSE DATABASE CONNECTION POOL
    # -------------------------------------------------

    def close(self):

        self.engine.dispose()

        print("Database resources released")


# =====================================================
# STEP 10: MAIN METHOD
# =====================================================

if __name__ == "__main__":

    pipeline = APIPipeline()
    try:
        pipeline.run()
    finally:
        pipeline.close()
