"""
Query Engine Module
Handles filtering and querying using PostgreSQL or pandas DataFrame fallback.
Designed to work with either:
 - a raw psycopg2 connection returned by DataLoader.get_db_connection()
 - a DBConnection-like wrapper exposing get_connection() as a context manager
"""

from typing import Dict, List, Optional, Any, Tuple
import pandas as pd
import traceback
import sys

from data_loader import DataLoader
from column_mapper import ColumnMapper


class QueryEngine:
    """Handles filtering and querying operations using PostgreSQL or pandas DataFrame fallback."""

    def __init__(self, data_loader: DataLoader):
        self.data_loader = data_loader
        self.column_mapper: Optional[ColumnMapper] = None
        self._initialize_column_mapper()

    # ----------------- Initialization / Column mapper -----------------
    def _initialize_column_mapper(self):
        """
        Initialize ColumnMapper using column names from DB (if available) or loaded DataFrame.
        Safe to call multiple times.
        """
        column_names = None

        # 1) If DataLoader offers explicit get_column_names(), use it
        try:
            if hasattr(self.data_loader, "get_column_names") and callable(self.data_loader.get_column_names):
                column_names = self.data_loader.get_column_names()
        except Exception:
            column_names = None

        # 2) If no explicit list and DB is available, try to query one row to infer names
        if not column_names:
            try:
                db = None
                try:
                    db = self.data_loader.get_db_connection()
                except Exception:
                    db = None

                if db is not None:
                    df = self._execute_query("SELECT * FROM collisions LIMIT 1")
                    if df is not None and not df.empty:
                        column_names = list(df.columns)
            except Exception:
                column_names = None

        # 3) Fallback: DataFrame loaded by DataLoader
        if not column_names:
            df = getattr(self.data_loader, "df", None)
            if df is not None:
                try:
                    column_names = list(df.columns)
                except Exception:
                    column_names = None

        if column_names:
            try:
                self.column_mapper = ColumnMapper(column_names)
            except Exception:
                self.column_mapper = None

    # ----------------- DB context helper -----------------
    def _db_conn_context(self):
        """
        Return a context-manager-like object that yields a raw psycopg2 connection.
        It supports two DataLoader patterns:
          - DataLoader.get_db_connection() returns a wrapper with .get_connection() context manager
          - DataLoader.get_db_connection() returns a raw psycopg2 connection object
        Usage:
            with self._db_conn_context() as conn:
                ...
        """

        class _Ctx:
            def __init__(self, outer):
                self.outer = outer
                self._conn = None
                self._use_wrapper_ctx = False
                self._wrapper_cm = None

            def __enter__(self):
                db = None
                try:
                    db = self.outer.data_loader.get_db_connection()
                except Exception:
                    db = None

                if db is None:
                    raise RuntimeError("Database connection not available")

                # If wrapper provides get_connection(), call it and return the yielded connection
                if hasattr(db, "get_connection") and callable(db.get_connection):
                    # db.get_connection() should be a context manager yielding a connection
                    self._use_wrapper_ctx = True
                    # return the context manager itself (enter it immediately)
                    self._wrapper_cm = db.get_connection()
                    return self._wrapper_cm.__enter__()
                # Otherwise db is a raw connection
                return db

            def __exit__(self, exc_type, exc, tb):
                # If we used wrapper cm, exit it
                if self._use_wrapper_ctx and self._wrapper_cm is not None:
                    try:
                        return self._wrapper_cm.__exit__(exc_type, exc, tb)
                    finally:
                        self._wrapper_cm = None
                # If we returned a raw connection, don't close it here (DataLoader/owner manages it)
                return False

        return _Ctx(self)

    # ----------------- DB -> DataFrame helper -----------------
    def _fetch_df_from_cursor(self, cur) -> pd.DataFrame:
        """Convert a DB cursor (after execute) to pandas DataFrame."""
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchall()
        try:
            df = pd.DataFrame(rows, columns=cols)
        except Exception:
            df = pd.DataFrame.from_records(rows, columns=cols)
        return df

    # ----------------- WHERE builder -----------------
    def _build_where_clause(self, filters: Dict[str, Any]) -> Tuple[str, List[Any]]:
        """
        Build SQL WHERE clause and params from provided filters.
        Returns: (where_clause_string, params_list)
        """
        if not filters:
            return "1=1", []

        conditions: List[str] = []
        params: List[Any] = []

        for filter_key, filter_value in (filters or {}).items():
            if filter_value is None:
                continue
            if isinstance(filter_value, list) and len(filter_value) == 0:
                continue

            column_name = self._map_filter_to_column(filter_key)
            if column_name is None:
                # skip unknown filters
                continue

            # special handling for 'year' -> operate on crash_date/crash_datetime
            if filter_key == "year" and column_name in ("crash_date", "crash_datetime"):
                if isinstance(filter_value, list):
                    # build OR-separated extract(year) = %s clauses
                    year_conditions = []
                    for v in filter_value:
                        year_conditions.append(f"EXTRACT(YEAR FROM {column_name}) = %s")
                        params.append(int(v))
                    conditions.append("(" + " OR ".join(year_conditions) + ")")
                    continue
                elif isinstance(filter_value, dict):
                    if "min" in filter_value:
                        conditions.append(f"EXTRACT(YEAR FROM {column_name}) >= %s")
                        params.append(int(filter_value["min"]))
                    if "max" in filter_value:
                        conditions.append(f"EXTRACT(YEAR FROM {column_name}) <= %s")
                        params.append(int(filter_value["max"]))
                    continue
                else:
                    conditions.append(f"EXTRACT(YEAR FROM {column_name}) = %s")
                    params.append(int(filter_value))
                    continue

            # generic handling
            if isinstance(filter_value, list):
                placeholders = ", ".join(["%s"] * len(filter_value))
                conditions.append(f"{column_name} IN ({placeholders})")
                params.extend(filter_value)
            elif isinstance(filter_value, dict):
                if "min" in filter_value:
                    conditions.append(f"{column_name} >= %s")
                    params.append(filter_value["min"])
                if "max" in filter_value:
                    conditions.append(f"{column_name} <= %s")
                    params.append(filter_value["max"])
            else:
                conditions.append(f"{column_name} = %s")
                params.append(filter_value)

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        return where_clause, params

    # ----------------- Execute query -----------------
    def _execute_query(self, query: str, params: Optional[List[Any]] = None) -> pd.DataFrame:
        """
        Execute SQL query and return pandas DataFrame.
        Handles both wrapper connections and raw psycopg2 connections.
        Returns empty DataFrame if execution fails.
        """
        try:
            db = None
            try:
                db = self.data_loader.get_db_connection()
            except Exception:
                db = None

            if db is None:
                return pd.DataFrame()

            # If db has get_connection() method (wrapper), prefer using it as context manager
            if hasattr(db, "get_connection") and callable(db.get_connection):
                with db.get_connection() as conn:
                    with conn.cursor() as cur:
                        cur.execute(query, params or [])
                        return self._fetch_df_from_cursor(cur)
            else:
                # treat db as raw psycopg2 connection
                conn = db
                with conn.cursor() as cur:
                    cur.execute(query, params or [])
                    return self._fetch_df_from_cursor(cur)

        except Exception as e:
            print("Error executing query:", e, file=sys.stderr)
            traceback.print_exc()
            return pd.DataFrame()

    # ----------------- DataFrame-mode helpers -----------------
    def _apply_filters_df(self, filters: Dict[str, Any]) -> pd.DataFrame:
        """
        Apply filters on self.data_loader.df and return filtered DataFrame.
        """
        df = getattr(self.data_loader, "df", None)
        if df is None:
            return pd.DataFrame()

        filtered = df.copy()

        for filter_key, filter_value in (filters or {}).items():
            if filter_value is None:
                continue
            if isinstance(filter_value, list) and len(filter_value) == 0:
                continue

            col = self._map_filter_to_column(filter_key)
            # special-case year if no mapping
            if filter_key == "year" and (col is None or col not in filtered.columns):
                crash_cols = [c for c in filtered.columns if "crash" in c.lower() and "date" in c.lower()]
                if not crash_cols:
                    continue
                crash_col = crash_cols[0]
                try:
                    filtered[crash_col] = pd.to_datetime(filtered[crash_col], errors="coerce")
                    if isinstance(filter_value, list):
                        filtered = filtered[filtered[crash_col].dt.year.isin([int(v) for v in filter_value])]
                    elif isinstance(filter_value, dict):
                        if "min" in filter_value:
                            filtered = filtered[filtered[crash_col].dt.year >= int(filter_value["min"])]
                        if "max" in filter_value:
                            filtered = filtered[filtered[crash_col].dt.year <= int(filter_value["max"])]
                    else:
                        filtered = filtered[filtered[crash_col].dt.year == int(filter_value)]
                except Exception:
                    continue
                continue

            if col is None or col not in filtered.columns:
                continue

            if isinstance(filter_value, list):
                filtered = filtered[filtered[col].isin(filter_value)]
            elif isinstance(filter_value, dict):
                if "min" in filter_value:
                    filtered = filtered[filtered[col] >= filter_value["min"]]
                if "max" in filter_value:
                    filtered = filtered[filtered[col] <= filter_value["max"]]
            else:
                filtered = filtered[filtered[col] == filter_value]

        return filtered

    # ----------------- Aggregations & queries -----------------
    def aggregate_by_group(self,
                           filters: Dict[str, Any],
                           group_by_columns: List[str],
                           aggregations: Optional[Dict[str, str]] = None) -> pd.DataFrame:
        """
        Aggregate either via SQL (DB mode) or pandas groupby (DF mode).
        aggregations: dict mapping output column -> SQL agg function
        """
        # DB mode
        db = None
        try:
            db = self.data_loader.get_db_connection()
        except Exception:
            db = None

        if db is not None:
            if self.column_mapper is None:
                self._initialize_column_mapper()

            where_clause, params = self._build_where_clause(filters)
            mapped_group_by = []
            for col in group_by_columns:
                mapped_group_by.append(self._map_filter_to_column(col) or col)

            if aggregations is None:
                aggregations = {
                    "collision_id": "COUNT",
                    "number_persons_injured": "SUM",
                    "number_persons_killed": "SUM"
                }

            agg_clauses = []
            for out_col, func in aggregations.items():
                mapped_col = self._map_filter_to_column(out_col) or out_col
                agg_clauses.append(f"{func}({mapped_col}) AS {out_col}")

            group_by_str = ", ".join(mapped_group_by) if mapped_group_by else ""
            agg_str = ", ".join(agg_clauses)

            query = f"""
                SELECT {group_by_str}{',' if group_by_str else ''} {agg_str}
                FROM collisions
                WHERE {where_clause}
            """
            if group_by_str:
                query += f"\nGROUP BY {group_by_str}\nORDER BY {group_by_str}"

            return self._execute_query(query, params)

        # DataFrame mode
        df_filtered = self._apply_filters_df(filters)
        if df_filtered.empty:
            return pd.DataFrame()

        mapped_group_by = [self._map_filter_to_column(c) or c for c in group_by_columns]
        mapped_group_by = [c for c in mapped_group_by if c in df_filtered.columns]

        if aggregations is None:
            aggregations = {
                "collision_id": "COUNT",
                "number_persons_injured": "SUM",
                "number_persons_killed": "SUM"
            }

        agg_dict = {}
        rename_map = {}
        for out_col, func in aggregations.items():
            mapped_col = self._map_filter_to_column(out_col) or out_col
            if func.upper() == "COUNT":
                if mapped_col in df_filtered.columns:
                    agg_dict[mapped_col] = agg_dict.get(mapped_col, []) + ["count"]
                    rename_map[f"{mapped_col}"] = out_col
                else:
                    agg_dict[df_filtered.columns[0]] = agg_dict.get(df_filtered.columns[0], []) + ["count"]
                    rename_map[f"{df_filtered.columns[0]}"] = out_col
            else:
                pandas_func = func.lower()
                if mapped_col in df_filtered.columns:
                    agg_dict[mapped_col] = agg_dict.get(mapped_col, []) + [pandas_func]
                    rename_map[f"{mapped_col}"] = out_col

        if mapped_group_by:
            grouped = df_filtered.groupby(mapped_group_by).agg(agg_dict)
            grouped.columns = ["_".join([part for part in col if part]) for col in grouped.columns.to_flat_index()]
            grouped = grouped.reset_index()
        else:
            out = {}
            for out_col, func in aggregations.items():
                mapped_col = self._map_filter_to_column(out_col) or out_col
                if func.upper() == "COUNT":
                    if mapped_col in df_filtered.columns:
                        out[out_col] = int(df_filtered[mapped_col].count())
                    else:
                        out[out_col] = int(len(df_filtered))
                elif func.upper() == "SUM":
                    out[out_col] = int(df_filtered[mapped_col].sum()) if mapped_col in df_filtered.columns else None
                else:
                    out[out_col] = None
            grouped = pd.DataFrame([out])

        # rename aggregated columns
        for src, out in rename_map.items():
            if src in grouped.columns:
                grouped = grouped.rename(columns={src: out})
            else:
                candidates = [c for c in grouped.columns if c.lower().startswith(src.lower())]
                if candidates:
                    grouped = grouped.rename(columns={candidates[0]: out})

        return grouped

    def apply_filters(self, filters: Dict[str, Any], limit: Optional[int] = None) -> pd.DataFrame:
        """
        Return rows matching filters. SQL when DB available, otherwise DataFrame mode.
        """
        db = None
        try:
            db = self.data_loader.get_db_connection()
        except Exception:
            db = None

        if db is not None:
            if self.column_mapper is None:
                self._initialize_column_mapper()

            where_clause, params = self._build_where_clause(filters)
            query = f"SELECT * FROM collisions WHERE {where_clause}"
            if limit is None:
                limit = 100000
            query += f" LIMIT {int(limit)}"
            return self._execute_query(query, params)

        filtered = self._apply_filters_df(filters)
        if limit is None:
            limit = 100000
        return filtered.iloc[:limit].copy()

    def apply_filters_chunked(self, filters: Dict[str, Any], chunk_size: int = 100000, offset: int = 0) -> Tuple[pd.DataFrame, int]:
        """
        Return a chunk of filtered results and total count.
        """
        db = None
        try:
            db = self.data_loader.get_db_connection()
        except Exception:
            db = None

        if db is not None:
            where_clause, params = self._build_where_clause(filters)
            count_query = f"SELECT COUNT(*) FROM collisions WHERE {where_clause}"
            try:
                # get total count
                if hasattr(db, "get_connection") and callable(db.get_connection):
                    with db.get_connection() as conn:
                        with conn.cursor() as cur:
                            cur.execute(count_query, params or [])
                            total_count = cur.fetchone()[0]
                else:
                    conn = db
                    with conn.cursor() as cur:
                        cur.execute(count_query, params or [])
                        total_count = cur.fetchone()[0]
            except Exception as e:
                print("Error getting count:", e, file=sys.stderr)
                return pd.DataFrame(), 0

            query = f"SELECT * FROM collisions WHERE {where_clause} LIMIT %s OFFSET %s"
            chunk_params = (params or []) + [chunk_size, offset]
            chunk_df = self._execute_query(query, chunk_params)
            return chunk_df, int(total_count)

        df_filtered = self._apply_filters_df(filters)
        total_count = len(df_filtered)
        chunk_df = df_filtered.iloc[offset: offset + chunk_size].copy()
        return chunk_df, int(total_count)

    # ----------------- Mapping -----------------
    def _map_filter_to_column(self, filter_key: str) -> Optional[str]:
        """
        Map logical filter name to actual DB/DF column.
        Explicit overrides to avoid wrong AI guesses.
        """
        # Force correct mapping for year
        if filter_key == "year":
            return "crash_date"

        # weather & traffic_control do not exist → keep them unmapped
        if filter_key in ("weather", "traffic_control"):
            return None

        # Normal mapping via ColumnMapper
        if self.column_mapper is None:
            self._initialize_column_mapper()

        if not self.column_mapper:
            return None

        try:
            return self.column_mapper.map_filter_to_column(filter_key)
        except Exception:
            return None

   

    # ----------------- Filter options -----------------
    def get_filter_options(self) -> Dict[str, Any]:
        """
        Return available options for common filters. Uses DB when available, otherwise DataFrame.
        Also returns column mappings under key '_column_mappings'.
        """
        db = None
        try:
            db = self.data_loader.get_db_connection()
        except Exception:
            db = None

        common_filters = [
            "borough", "vehicle_type", "contributing_factor", "injury_type",
            "driver_gender", "vehicle_make", "weather", "traffic_control"
        ]

        options: Dict[str, Any] = {}

        def fetch_distinct(col: str):
            q = f"SELECT DISTINCT {col} FROM collisions WHERE {col} IS NOT NULL ORDER BY {col} LIMIT 100"
            return self._execute_query(q)

        if db is not None:
            if self.column_mapper is None:
                self._initialize_column_mapper()

            for filter_key in common_filters:
                col = self._map_filter_to_column(filter_key)
                if not col:
                    options[filter_key] = None
                    continue
                try:
                    df = fetch_distinct(col)
                    if not df.empty and col in df.columns:
                        vals = df[col].dropna().astype(str).tolist()
                        vals = [v for v in vals if v and v.strip() and v.lower() != "nan"]
                        options[filter_key] = sorted(list(set(vals)))[:100]
                    else:
                        options[filter_key] = []
                except Exception as e:
                    print(f"Error fetching options for {filter_key}: {e}", file=sys.stderr)
                    options[filter_key] = []

            # years
            try:
                q = "SELECT MIN(EXTRACT(YEAR FROM crash_date)) as min_year, MAX(EXTRACT(YEAR FROM crash_date)) as max_year FROM collisions WHERE crash_date IS NOT NULL"
                df = self._execute_query(q)
                if not df.empty and "min_year" in df.columns and not pd.isna(df["min_year"].iloc[0]):
                    min_year = int(df["min_year"].iloc[0])
                    max_year = int(df["max_year"].iloc[0])
                    year_q = "SELECT DISTINCT EXTRACT(YEAR FROM crash_date) as year FROM collisions WHERE crash_date IS NOT NULL ORDER BY year"
                    yf = self._execute_query(year_q)
                    available = []
                    if not yf.empty and "year" in yf.columns:
                        available = sorted([int(x) for x in yf["year"].dropna().astype(int).tolist()])
                    options["year"] = {"min": min_year, "max": max_year, "available": available}
            except Exception as e:
                print("Error fetching year range:", e, file=sys.stderr)

            if self.column_mapper:
                try:
                    options["_column_mappings"] = self.column_mapper.get_all_mappings()
                except Exception:
                    options["_column_mappings"] = {}

            return options

        # DataFrame mode
        df = getattr(self.data_loader, "df", None)
        if df is None:
            return {}

        for filter_key in common_filters:
            col = self._map_filter_to_column(filter_key)
            if not col or col not in df.columns:
                options[filter_key] = []
                continue
            try:
                vals = df[col].dropna().astype(str).unique().tolist()
                vals = [v for v in vals if v and v.strip() and v.lower() != "nan"]
                options[filter_key] = sorted(vals)[:100]
            except Exception:
                options[filter_key] = []

        # years from DataFrame
        crash_col = None
        for c in df.columns:
            if "crash" in c.lower() and "date" in c.lower():
                crash_col = c
                break
        if crash_col:
            try:
                ser = pd.to_datetime(df[crash_col], errors="coerce")
                years = ser.dt.year.dropna().astype(int)
                if not years.empty:
                    options["year"] = {"min": int(years.min()), "max": int(years.max()), "available": sorted(years.unique().tolist())}
            except Exception:
                pass

        if self.column_mapper:
            try:
                options["_column_mappings"] = self.column_mapper.get_all_mappings()
            except Exception:
                options["_column_mappings"] = {}

        return options
