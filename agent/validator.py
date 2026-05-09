import re
import pandas as pd
from datetime import datetime, timezone


class Validator:
    def validate_request(self, query: str) -> tuple[bool, str]:
        if not query.strip():
            return False, "Query is empty."
        return True, ""

    def validate_columns(self, requested_columns: list, available_columns: list) -> tuple[bool, str]:
        invalid = [c for c in requested_columns if c not in available_columns]
        if invalid:
            return False, f"Column(s) not found: {', '.join(invalid)}"
        return True, ""

    def validate_sort_rules(self, rules: dict) -> tuple[bool, str]:
        if "columns" not in rules or not rules["columns"]:
            return False, "Sort requires at least one column."
        return True, ""

    def validate_data_integrity(self, data: pd.DataFrame) -> list[str]:
        warnings = []
        if data.empty:
            warnings.append("Dataset is empty.")
        null_pct = (data.isna().sum() / len(data)) * 100
        for col in data.columns:
            if null_pct[col] > 50:
                warnings.append(f"'{col}' has {null_pct[col]:.1f}% null values.")
        dupes = data.duplicated().sum()
        if dupes:
            warnings.append(f"{dupes} duplicate row(s) detected.")
        return warnings


class OutputFormatter:
    @staticmethod
    def format_table(df: pd.DataFrame, title: str = "", source: str = "") -> str:
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        lines = []
        if title:
            lines.append(f"{title} | [{len(df)} records]")
        lines.append("─" * 80)
        if df.empty:
            lines.append("No results found.")
        else:
            lines.append(df.to_string(index=True, max_rows=100, max_cols=20))
            if len(df) > 100:
                lines.append(f"... ({len(df) - 100} additional rows omitted)")
        lines.append("─" * 80)
        lines.append(f"Source: {source} | Timestamp: {timestamp}")
        return "\n".join(lines)

    @staticmethod
    def format_schema(schema: dict, source: str = "") -> str:
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        lines = [f"SCHEMA | [{source}]", "─" * 80]
        lines.append(f"{'Column':<25} {'Dtype':<15} {'Non-Null':<10} {'Nulls':<8} {'Unique':<8}")
        lines.append("─" * 80)
        for col, info in schema.items():
            lines.append(f"{col:<25} {info['dtype']:<15} {info['non_null']:<10} {info['null_count']:<8} {info['unique_count']:<8}")
        lines.append("─" * 80)
        lines.append(f"Total: {len(schema)} columns | Timestamp: {timestamp}")
        return "\n".join(lines)

    @staticmethod
    def format_validation_warnings(warnings: list[str]) -> str:
        if not warnings:
            return ""
        lines = ["VALIDATION WARNINGS", "─" * 80]
        for w in warnings:
            lines.append(f"  ! {w}")
        lines.append("─" * 80)
        return "\n".join(lines)

    @staticmethod
    def export_to_file(df: pd.DataFrame, path: str, fmt: str = "csv"):
        fmt = fmt.lower()
        if fmt == "csv":
            df.to_csv(path, index=False)
        elif fmt in ("xlsx", "xls"):
            df.to_excel(path, index=False)
        elif fmt == "json":
            df.to_json(path, orient="records", indent=2)
        else:
            raise ValueError(f"Unsupported export format: {fmt}")
