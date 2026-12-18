#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Turso (libSQL) HTTP Pipeline API Adaptörü (Python Standart Kütüphanesi ile).
Harici pip paketi gerektirmez; sqlite3.Connection / Cursor arayüzünü taklit eder.
"""

import json
import urllib.request
import urllib.error


def _encode_arg(val):
    if val is None:
        return {"type": "null"}
    if isinstance(val, bool):
        return {"type": "integer", "value": "1" if val else "0"}
    if isinstance(val, int):
        return {"type": "integer", "value": str(val)}
    if isinstance(val, float):
        return {"type": "float", "value": val}
    return {"type": "text", "value": str(val)}


def _decode_cell(cell):
    ctype = cell.get("type")
    if ctype == "null":
        return None
    val = cell.get("value")
    if ctype == "integer":
        return int(val) if val is not None else None
    if ctype == "float":
        return float(val) if val is not None else None
    return val


class TursoCursor:
    def __init__(self, conn):
        self.conn = conn
        self._rows = []
        self._idx = 0
        self.lastrowid = None

    def execute(self, sql, params=()):
        sql_clean = sql.strip()
        # PRAGMA journal_mode=WAL Turso HTTP'de gereksizdir
        if sql_clean.upper().startswith("PRAGMA"):
            return self
        res = self.conn._pipeline([{"sql": sql, "args": [_encode_arg(p) for p in params]}])
        r0 = res[0]
        cols = [c["name"] for c in r0.get("cols", [])]
        self._rows = [
            {cols[i]: _decode_cell(cell) for i, cell in enumerate(row)}
            for row in r0.get("rows", [])
        ]
        self._idx = 0
        lir = r0.get("last_insert_rowid")
        self.lastrowid = int(lir) if lir is not None else None
        return self

    def executemany(self, sql, seq_of_params):
        stmts = [{"sql": sql, "args": [_encode_arg(p) for p in params]} for params in seq_of_params]
        # 200'erli paketler halinde gönder
        for i in range(0, len(stmts), 200):
            self.conn._pipeline(stmts[i:i + 200])
        return self

    def fetchone(self):
        if self._idx >= len(self._rows):
            return None
        row = self._rows[self._idx]
        self._idx += 1
        return row

    def fetchall(self):
        rows = self._rows[self._idx:]
        self._idx = len(self._rows)
        return rows


class TursoConnection:
    def __init__(self, url: str, auth_token: str):
        base = url.strip().rstrip("/")
        if base.startswith("libsql://"):
            base = "https://" + base[len("libsql://"):]
        self.endpoint = f"{base}/v2/pipeline"
        self.auth_token = auth_token.strip()
        self.row_factory = None

    def _pipeline(self, stmts):
        if not stmts:
            return []
        reqs = [{"type": "execute", "stmt": s} for s in stmts]
        reqs.append({"type": "close"})
        body = json.dumps({"requests": reqs}).encode("utf-8")
        req = urllib.request.Request(
            self.endpoint,
            data=body,
            headers={
                "Authorization": f"Bearer {self.auth_token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Turso HTTP {e.code}: {err_body}")

        out = []
        for item in data.get("results", []):
            if item.get("type") == "error":
                raise RuntimeError(f"Turso SQL Hatası: {item.get('error')}")
            resp_obj = item.get("response", {})
            if resp_obj.get("type") == "execute":
                out.append(resp_obj.get("result", {}))
        return out

    def cursor(self):
        return TursoCursor(self)

    def execute(self, sql, params=()):
        cur = self.cursor()
        cur.execute(sql, params)
        return cur

    def commit(self):
        # HTTP pipeline sorguları otomatik commit edilir
        pass

    def close(self):
        pass
