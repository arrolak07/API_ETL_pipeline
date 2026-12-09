# API ETL Pipeline – Python, Pandas & PostgreSQL

## 1. Project Overview

This project implements an end-to-end **ETL (Extract, Transform, Load) pipeline** using Python. It extracts data from an external REST API, validates and cleans the incoming data, performs transformations using Pandas, and loads the processed records into a PostgreSQL database.

The pipeline uses the JSONPlaceholder Posts API as its data source.

The objective is to demonstrate how to build a structured, reusable, and reliable data pipeline that handles API ingestion, data quality checks, transformation, local data storage, and database integration.

### Key Features

- Extract data from a REST API.
- Store original API responses in JSON format.
- Validate incoming records and required fields.
- Clean and standardize data using Pandas.
- Handle missing values, invalid records, and duplicates.
- Generate additional analytical columns.
- Save transformed data as CSV files.
- Load processed records into PostgreSQL.
- Implement UPSERT logic to handle duplicate primary keys.
- Use environment variables to manage database credentials.
- Implement exception handling and database resource management.

---

## 2. Project Architecture

The pipeline follows a sequential ETL architecture.

```text
          REST API
              |
              |
       DATA EXTRACTION
              |
              v
       Raw JSON Storage
         data/raw/
              |
              v
       DATA VALIDATION
              |
              v
         DATA CLEANING
              |
              v
      DATA TRANSFORMATION
              |
              v
     Processed CSV Storage
       data/processed/
              |
              v
       DATA LOADING
              |
              v
          PostgreSQL
```

### Pipeline Workflow

| Stage | Description |
|---|---|
| Extract | Retrieve posts from the JSONPlaceholder API. |
| Raw Storage | Save the original API response as JSON. |
| Validate | Verify required fields and record structures. |
| Clean | Handle missing values, invalid IDs, empty strings, and duplicates. |
| Transform | Generate title length, body word count, and extraction timestamp. |
| Processed Storage | Save the transformed dataset as CSV. |
| Load | Insert or update records in PostgreSQL. |

---

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Requests | Communicate with REST APIs |
| Pandas | Data cleaning and transformation |
| JSON | Store raw API responses |
| PostgreSQL | Target relational database |
| SQLAlchemy | Database connectivity and SQL execution |
| python-dotenv | Load environment variables |
| pathlib | Manage file and directory paths |
| Logging | Capture pipeline execution errors |
| Git & GitHub | Version control and project management |

---

## 4. Project Structure

```text
API_ETL_Pipeline/
│
├── data/
│   ├── raw/
│   │   └── posts.json
│   │
│   └── processed/
│       └── posts_clean.csv
│
├── pipeline.py
│
├── analytics.sql
│
├── schema.sql
│
├── requirements.txt
│
├── pyproject.toml
│
├── uv.lock
│
├── .env
│
├── .gitignore
│
└── README.md
```

### Directory Description

- **data/raw/** – Stores the original JSON response received from the API.
- **data/processed/** – Stores the cleaned and transformed CSV dataset.
- **pipeline.py** – Contains the complete ETL pipeline implementation.
- **schema.sql** – Defines the PostgreSQL table structure.
- **analytics.sql** – Contains SQL queries for analyzing the loaded data.
- **requirements.txt** – Lists the Python dependencies.
- **pyproject.toml** – Contains project and dependency configuration.
- **uv.lock** – Maintains locked dependency versions.
- **.env** – Stores database connection credentials.

The `data/raw` and `data/processed` directories are automatically created when the pipeline is initialized.

---

## 5. Data Source

**API:** JSONPlaceholder Posts API

Endpoint:

https://jsonplaceholder.typicode.com/posts

The API provides sample post records in JSON format.

### Sample API Response

```json
{
    "userId": 1,
    "id": 1,
    "title": "sunt aut facere repellat provident",
    "body": "quia et suscipit suscipit..."
}
```

### Source Fields

| Column | Description |
|---|---|
| userId | Identifier of the user who created the post |
| id | Unique identifier of the post |
| title | Title of the post |
| body | Content of the post |

The pipeline retrieves the API response and stores the original data in:

`data/raw/posts.json`

---

## 6. ETL Pipeline Implementation

### Step 1: Data Extraction

The pipeline sends an HTTP GET request to the JSONPlaceholder API using the Requests library.

Key operations:

- Connect to the API endpoint.
- Set a 30-second request timeout.
- Check the HTTP response status.
- Convert the JSON response into Python objects.
- Verify that the response is a list.
- Save the original response as a JSON file.

**Output:** `data/raw/posts.json`

### Step 2: Data Validation

Before processing, the pipeline checks whether the incoming records satisfy the expected structure.

Required fields:

- userId
- id
- title
- body

Validation checks:

- Ensure the API response is not empty.
- Verify that each record is a dictionary.
- Check whether all required columns exist.
- Raise an exception if a required field is missing.

This prevents structurally invalid records from moving into subsequent processing stages.

### Step 3: Data Cleaning

Pandas is used to clean and standardize the extracted dataset.

The following operations are performed:

| Operation | Description |
|---|---|
| DataFrame conversion | Convert the list of dictionaries into a Pandas DataFrame. |
| Column renaming | Rename `userId` to `user_id`. |
| Numeric conversion | Convert `id` and `user_id` into numeric values. |
| Invalid value handling | Convert invalid numeric values into NULL using `errors='coerce'`. |
| Text standardization | Convert title and body into string types and remove leading/trailing spaces. |
| NULL handling | Remove records with missing required values. |
| Empty string handling | Remove records with empty title or body. |
| Integer validation | Remove IDs containing decimal values. |
| ID validation | Remove zero and negative IDs. |
| Deduplication | Remove duplicate posts using `id` as the deduplication key. |

After cleaning, the pipeline displays:

- Original record count.
- Cleaned record count.
- Number of removed records.

### Step 4: Data Transformation

The transformation stage creates additional fields to make the dataset more useful for downstream analysis.

Three additional columns are generated:

**1. title_length**

Calculates the number of characters in the post title.

```python
df["title_length"] = df["title"].str.len()
```

**2. body_word_count**

Calculates the total number of words in the post body.

```python
df["body_word_count"] = (
    df["body"].str.split().str.len()
)
```

**3. extracted_at**

Captures the timestamp when the data extraction and transformation process runs.

```python
extraction_time = datetime.now(timezone.utc)

df["extracted_at"] = extraction_time
```

The final dataset contains:

| Column | Description |
|---|---|
| id | Unique post identifier |
| user_id | User identifier |
| title | Cleaned post title |
| body | Cleaned post content |
| title_length | Number of characters in the title |
| body_word_count | Number of words in the body |
| extracted_at | UTC extraction timestamp |

The transformed dataset is saved as:

`data/processed/posts_clean.csv`

### Step 5: Data Loading

The final transformed dataset is loaded into PostgreSQL using SQLAlchemy.

The pipeline uses parameterized SQL statements to insert records into the `posts` table.

**UPSERT Implementation**

The pipeline uses PostgreSQL's `ON CONFLICT` clause.

```sql
ON CONFLICT (id)
DO UPDATE SET
    user_id = EXCLUDED.user_id,
    title = EXCLUDED.title,
    body = EXCLUDED.body,
    title_length = EXCLUDED.title_length,
    body_word_count = EXCLUDED.body_word_count,
    extracted_at = EXCLUDED.extracted_at;
```

This provides the following behavior:

- If a post ID does not exist, a new record is inserted.
- If a post ID already exists, the existing record is updated.
- Duplicate primary-key insertion errors are avoided.

The database operation is executed inside a SQLAlchemy transaction using `engine.begin()`.

If the transaction fails, the database changes are rolled back.

---

## 7. PostgreSQL Database Configuration

The pipeline uses environment variables to securely manage database credentials.

Create a `.env` file in the project root directory.

### Environment Variables

```env
DB_USER=your_postgres_username
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5433
DB_NAME=your_database_name
```

**Important:** Replace the placeholder values with your actual PostgreSQL connection details.

The default port configured in the Python pipeline is `5433`. Change it if your PostgreSQL server uses a different port.

### Database Table Schema

Create the target database and execute the following SQL statement to create the `posts` table.

```sql
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    title_length INTEGER,
    body_word_count INTEGER,
    extracted_at TIMESTAMPTZ
);
```

The table schema must match the columns used in the pipeline's INSERT statement.

---

## 8. Installation and Execution

### Prerequisites

Make sure the following are installed:

- Python 3.10 or higher
- PostgreSQL
- Git
- pip or uv

### Step 1: Clone the repository

```bash
git clone https://github.com/arrolak07/API_ETL_Pipeline.git
```

### Step 2: Navigate into the project

```bash
cd API_ETL_Pipeline
```

### Step 3: Create a virtual environment

Using Python:

```bash
python -m venv .venv
```

Activate it on macOS/Linux:

```bash
source .venv/bin/activate
```

### Step 4: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure database credentials

Create the `.env` file and provide your PostgreSQL connection details.

### Step 6: Create the PostgreSQL table

Execute the SQL statement from `schema.sql` or the database schema section above.

### Step 7: Run the pipeline

```bash
python pipeline.py
```

---

## 9. Error Handling and Reliability

The pipeline includes several mechanisms to improve execution reliability.

| Mechanism | Purpose |
|---|---|
| API timeout | Prevent requests from waiting indefinitely. |
| HTTP status validation | Detect unsuccessful API responses. |
| Schema validation | Prevent structurally invalid data from proceeding. |
| Data cleaning | Remove invalid and duplicate records. |
| Environment validation | Detect missing database configuration. |
| SQL transactions | Ensure database operations are committed or rolled back together. |
| UPSERT | Prevent duplicate-key insertion failures. |
| Exception logging | Capture pipeline execution errors. |
| Connection pool disposal | Release database resources after execution. |

---

## 10. SQL Analytics

Once the records are loaded into PostgreSQL, SQL can be used to analyze the dataset.

Example analytical questions:

1. How many posts are available?
2. How many posts were created by each user?
3. Which posts have the longest titles?
4. Which posts have the highest word counts?
5. What is the average title length?
6. What is the average body word count?

These queries are maintained separately in `analytics.sql`.

---

## 11. Future Enhancements

The current implementation provides a foundation for a more advanced production-oriented ETL pipeline.

Potential enhancements include:

- Implement incremental API extraction.
- Introduce retry mechanisms with exponential backoff.
- Add structured logging instead of print statements.
- Implement configurable API endpoints.
- Add automated data quality reports.
- Introduce API pagination for larger datasets.
- Implement orchestration using Apache Airflow or Prefect.
- Containerize the application using Docker.
- Add automated tests using Pytest.
- Implement CI/CD using GitHub Actions.
- Add monitoring and pipeline execution metrics.

---

## 12. Key Learning Outcomes

Through this project, the following data engineering concepts are demonstrated:

- Working with REST APIs and JSON data.
- Building Python-based ETL pipelines.
- Understanding raw and processed data layers.
- Implementing data validation and quality checks.
- Cleaning and transforming data using Pandas.
- Working with relational databases.
- Writing parameterized SQL queries.
- Understanding database transactions and UPSERT operations.
- Managing configuration through environment variables.
- Structuring reusable Python applications using classes and methods.
- Implementing exception handling and resource cleanup.

---

## 13. Author

**Project:** API ETL Pipeline

**Repository:** [API_ETL_Pipeline](https://github.com/arrolak07/API_ETL_Pipeline)

**Technology Stack:** Python | Pandas | REST API | PostgreSQL | SQLAlchemy

---

*This project is developed as a hands-on data engineering implementation to demonstrate the complete lifecycle of API-based data ingestion, processing, and database loading.*
