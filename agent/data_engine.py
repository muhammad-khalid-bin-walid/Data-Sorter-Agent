import pandas as pd
import re


class DataEngine:
    def __init__(self, data: pd.DataFrame):
        self.data = data.copy()

    def sort(self, columns: list, ascending: bool = True, na_position: str = "last") -> pd.DataFrame:
        for col in columns:
            if col not in self.data.columns:
                raise ValueError(f"Column not found: {col}")
        result = self.data.sort_values(by=columns, ascending=ascending, na_position=na_position)
        result = result.reset_index(drop=True)
        return result

    def search_exact(self, column: str, value) -> pd.DataFrame:
        if column not in self.data.columns:
            raise ValueError(f"Column not found: {column}")
        result = self.data[self.data[column] == value]
        return result.reset_index(drop=True)

    def search_contains(self, column: str, value: str, case_sensitive: bool = False) -> pd.DataFrame:
        if column not in self.data.columns:
            raise ValueError(f"Column not found: {column}")
        mask = self.data[column].astype(str).str.contains(re.escape(value), case=case_sensitive, na=False)
        result = self.data[mask]
        return result.reset_index(drop=True)

    def search_regex(self, column: str, pattern: str) -> pd.DataFrame:
        if column not in self.data.columns:
            raise ValueError(f"Column not found: {column}")
        try:
            mask = self.data[column].astype(str).str.match(pattern, na=False)
            result = self.data[mask]
        except re.error as e:
            raise ValueError(f"Invalid regex pattern: {e}")
        return result.reset_index(drop=True)

    def search_range(self, column: str, min_val=None, max_val=None) -> pd.DataFrame:
        if column not in self.data.columns:
            raise ValueError(f"Column not found: {column}")
        mask = pd.Series([True] * len(self.data), index=self.data.index)
        if min_val is not None:
            mask &= self.data[column] >= min_val
        if max_val is not None:
            mask &= self.data[column] <= max_val
        result = self.data[mask]
        return result.reset_index(drop=True)

    def filter_multi(self, conditions: list) -> pd.DataFrame:
        result = self.data.copy()
        for cond in conditions:
            col = cond["column"]
            op = cond["operator"]
            val = cond["value"]
            if col not in result.columns:
                raise ValueError(f"Column not found: {col}")
            if op == "==":
                result = result[result[col] == val]
            elif op == "!=":
                result = result[result[col] != val]
            elif op == ">":
                result = result[result[col] > val]
            elif op == "<":
                result = result[result[col] < val]
            elif op == ">=":
                result = result[result[col] >= val]
            elif op == "<=":
                result = result[result[col] <= val]
            elif op == "contains":
                result = result[result[col].astype(str).str.contains(re.escape(str(val)), na=False)]
            else:
                raise ValueError(f"Unsupported operator: {op}")
        return result.reset_index(drop=True)

    def group_aggregate(self, group_columns: list, agg_column: str, agg_func: str) -> pd.DataFrame:
        for col in group_columns:
            if col not in self.data.columns:
                raise ValueError(f"Column not found: {col}")
        if agg_column not in self.data.columns:
            raise ValueError(f"Aggregation column not found: {agg_column}")
        func_map = {"sum": "sum", "mean": "mean", "count": "count", "min": "min", "max": "max", "std": "std"}
        if agg_func not in func_map:
            raise ValueError(f"Unsupported aggregation function: {agg_func}")
        result = self.data.groupby(group_columns)[agg_column].agg(func_map[agg_func]).reset_index()
        return result

    def list_columns(self) -> pd.DataFrame:
        records = []
        for col in self.data.columns:
            records.append({
                "Column": col,
                "Dtype": str(self.data[col].dtype),
                "Non-Null": int(self.data[col].notna().sum()),
                "Null Count": int(self.data[col].isna().sum()),
                "Unique Values": int(self.data[col].nunique()),
            })
        return pd.DataFrame(records)

    def get_sample(self, n: int = 5) -> pd.DataFrame:
        return self.data.head(n)
