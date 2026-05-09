import pandas as pd
import sqlite3
import json
import os


class DataLoader:
    SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".json", ".tsv", ".db", ".sqlite"}

    def __init__(self):
        self.data = None
        self.source_path = None
        self.schema = None

    def load(self, path: str) -> pd.DataFrame:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Source not found: {path}")

        ext = os.path.splitext(path)[1].lower()
        self.source_path = path

        if ext == ".csv":
            self.data = pd.read_csv(path)
        elif ext in (".xlsx", ".xls"):
            self.data = pd.read_excel(path)
        elif ext == ".json":
            self.data = pd.read_json(path)
        elif ext == ".tsv":
            self.data = pd.read_csv(path, sep="\t")
        elif ext in (".db", ".sqlite"):
            self.data = self._load_sqlite(path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

        self._infer_schema()
        return self.data

    def load_from_dict(self, data: dict | list) -> pd.DataFrame:
        self.data = pd.DataFrame(data)
        self.source_path = "memory_input"
        self._infer_schema()
        return self.data

    def _load_sqlite(self, path: str) -> pd.DataFrame:
        conn = sqlite3.connect(path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        if not tables:
            conn.close()
            raise ValueError("No tables found in database.")
        df_list = []
        for table in tables:
            df = pd.read_sql_query(f"SELECT * FROM [{table}]", conn)
            df["_source_table"] = table
            df_list.append(df)
        conn.close()
        return pd.concat(df_list, ignore_index=True)

    def _infer_schema(self):
        self.schema = {
            col: {
                "dtype": str(self.data[col].dtype),
                "non_null": int(self.data[col].notna().sum()),
                "null_count": int(self.data[col].isna().sum()),
                "unique_count": int(self.data[col].nunique()),
            }
            for col in self.data.columns
        }

    def get_schema(self) -> dict:
        return self.schema

    def get_columns(self) -> list:
        return list(self.data.columns) if self.data is not None else []

    def get_row_count(self) -> int:
        return len(self.data) if self.data is not None else 0
