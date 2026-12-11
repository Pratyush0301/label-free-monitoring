"""DuckDB store: what the service scored, what the monitor concluded, and delayed labels.

Tables
- inputs:        one row per scored application (request_id, row_id, model, month, features)
- predictions:   score and decision per application
- labels:        outcomes, loaded whenever they arrive; read only through released_labels()
- chunk_summary: one row per monitored request (label-free statistics and alerts)

Labels are never read directly by monitoring queries: `released_labels(as_of)` applies the
label delay in SQL, the same rule as `LabelStore` in the replay.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

SCHEMA = """
CREATE TABLE IF NOT EXISTS predictions (
    request_id VARCHAR, row_id BIGINT, model VARCHAR, month INTEGER,
    score DOUBLE, flagged BOOLEAN, threshold DOUBLE, scored_at TIMESTAMP DEFAULT now()
);
CREATE TABLE IF NOT EXISTS labels (
    row_id BIGINT, model VARCHAR, month INTEGER, label INTEGER
);
"""

QUERIES = {
    # Volume, score and decision drift per month, with the monitor's alert rate
    "monthly_overview": """
        SELECT p.model, p.month,
               count(*)                         AS applications,
               avg(p.score)                     AS mean_score,
               avg(p.flagged::INT)              AS flag_rate,
               any_value(s.chunks)              AS chunks_monitored,
               any_value(s.alert_share)         AS alert_share,
               any_value(s.mean_est_recall)     AS mean_est_recall
        FROM predictions p
        LEFT JOIN (
            SELECT model, month, count(*) AS chunks, avg(alert::INT) AS alert_share,
                   avg(cbpe_recall) AS mean_est_recall
            FROM chunk_summary GROUP BY ALL
        ) s USING (model, month)
        GROUP BY ALL ORDER BY p.model, p.month
    """,
    # Realised performance on labels released by `as_of` (the delayed truth)
    "realised_performance": """
        SELECT p.model, p.month,
               count(*) FILTER (WHERE l.label = 1)                        AS frauds,
               avg(p.flagged::INT) FILTER (WHERE l.label = 1)            AS recall,
               avg(p.flagged::INT) FILTER (WHERE l.label = 0)            AS fpr
        FROM predictions p
        JOIN released_labels($as_of) l USING (row_id, model, month)
        GROUP BY ALL ORDER BY p.model, p.month
    """,
    # Chunks that alerted, with the feature the diagnosis points to
    "alert_log": """
        SELECT model, month, request_id, round(cbpe_recall, 4) AS est_recall,
               round(cbpe_recall_drop, 4) AS est_drop, hard_dq,
               max_psi_feature, dq_missing_feature
        FROM chunk_summary WHERE alert ORDER BY model, month, request_id
    """,
}


class Store:
    def __init__(self, path: str | Path = ":memory:", label_delay: int = 2):
        self.con = duckdb.connect(str(path))
        self.con.execute(SCHEMA)
        self.con.execute(
            "CREATE OR REPLACE MACRO released_labels(as_of) AS TABLE "
            f"SELECT * FROM labels WHERE month + {int(label_delay)} <= as_of"
        )

    def _append(self, table: str, df: pd.DataFrame) -> None:
        self.con.register("_df", df)
        exists = self.con.execute(
            "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [table]
        ).fetchone()[0]
        if exists:
            self.con.execute(f"INSERT INTO {table} BY NAME SELECT * FROM _df")
        else:
            self.con.execute(f"CREATE TABLE {table} AS SELECT * FROM _df")
        self.con.unregister("_df")

    def log_scoring(
        self, request_id: str, model: str, month: int, inputs: pd.DataFrame, scores, threshold
    ) -> None:
        ids = inputs.index.to_numpy()
        feats = inputs.reset_index(drop=True).assign(
            request_id=request_id, row_id=ids, model=model, month=month
        )
        self._append("inputs", feats)
        preds = pd.DataFrame(
            {
                "request_id": request_id,
                "row_id": ids,
                "model": model,
                "month": month,
                "score": scores,
                "flagged": scores > threshold,
                "threshold": threshold,
            }
        )
        self._append("predictions", preds)

    def add_labels(self, df: pd.DataFrame) -> None:
        """df: row_id, model, month, label. Stored as they arrive; read via released_labels."""
        self._append("labels", df[["row_id", "model", "month", "label"]])

    def add_chunk_summaries(self, df: pd.DataFrame) -> None:
        self._append("chunk_summary", df)

    def unmonitored_requests(self, model: str) -> list[str]:
        done = (
            "SELECT request_id FROM chunk_summary WHERE model = $m"
            if self._has("chunk_summary")
            else "SELECT NULL AS request_id WHERE false"
        )
        q = f"""SELECT DISTINCT request_id, min(month) AS month, min(scored_at) AS t
                FROM predictions WHERE model = $m AND request_id NOT IN ({done})
                GROUP BY request_id ORDER BY t, request_id"""
        return [r[0] for r in self.con.execute(q, {"m": model}).fetchall()]

    def request_inputs(self, request_id: str) -> pd.DataFrame:
        df = self.con.execute(
            "SELECT * FROM inputs WHERE request_id = ? ORDER BY row_id", [request_id]
        ).df()
        return df.set_index("row_id")

    def released_labels(self, as_of: int) -> pd.DataFrame:
        return self.con.execute("SELECT * FROM released_labels(?)", [as_of]).df()

    def query(self, name: str, **params) -> pd.DataFrame:
        sql = QUERIES[name]
        if name == "monthly_overview" and not self._has("chunk_summary"):
            sql = sql.replace(
                "FROM chunk_summary GROUP BY ALL",
                "FROM (SELECT NULL::VARCHAR AS model, NULL::INT AS month, NULL::BOOLEAN AS alert, "
                "NULL::DOUBLE AS cbpe_recall WHERE false) GROUP BY ALL",
            )
        return self.con.execute(sql, params or None).df()

    def _has(self, table: str) -> bool:
        return bool(
            self.con.execute(
                "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [table]
            ).fetchone()[0]
        )
