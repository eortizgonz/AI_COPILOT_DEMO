"""Cliente simple para conectar la demo Manufacturing AI Copilot con SAP MII.

Este modulo no requiere librerias externas. Usa urllib de Python y variables de entorno.

Variables soportadas:
- MII_ENABLED=true|false
- MII_BASE_URL=https://servidor:puerto/XMII
- MII_USER=usuario
- MII_PASSWORD=password
- MII_VERIFY_SSL=true|false
- MII_PRODUCTION_QUERY=/Illuminator?QueryTemplate=Proyecto/Query/GetProduction&Content-Type=text/json
- MII_TICKETS_QUERY=/Illuminator?QueryTemplate=Proyecto/Query/GetTickets&Content-Type=text/json

Formato esperado de respuesta MII:
1) JSON con lista directa: [{...}, {...}]
2) JSON con clave rows, data o Rowsets.Rowset[0].Row
3) XML Rowsets clasico de MII: <Rowsets><Rowset><Row><line>...</line></Row></Rowset></Rowsets>
"""

from __future__ import annotations

import base64
import json
import os
import ssl
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Tuple


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


class MIIClient:
    def __init__(self) -> None:
        self.enabled = env_bool("MII_ENABLED", False)
        self.base_url = os.getenv("MII_BASE_URL", "").rstrip("/")
        self.user = os.getenv("MII_USER", "")
        self.password = os.getenv("MII_PASSWORD", "")
        self.verify_ssl = env_bool("MII_VERIFY_SSL", True)
        self.production_query = os.getenv(
            "MII_PRODUCTION_QUERY",
            "/Illuminator?QueryTemplate=ManufacturingAI/Production/GetProduction&Content-Type=text/json",
        )
        self.tickets_query = os.getenv(
            "MII_TICKETS_QUERY",
            "/Illuminator?QueryTemplate=ManufacturingAI/Tickets/GetOpenTickets&Content-Type=text/json",
        )

    def configured(self) -> bool:
        return bool(self.enabled and self.base_url and self.user and self.password)

    def status(self) -> Dict[str, Any]:
        if not self.enabled:
            return {
                "mode": "CSV_SIMULADO",
                "connected": False,
                "message": "MII_ENABLED no esta activo. La demo usa CSV simulados.",
            }
        missing = [name for name, value in {
            "MII_BASE_URL": self.base_url,
            "MII_USER": self.user,
            "MII_PASSWORD": self.password,
        }.items() if not value]
        if missing:
            return {
                "mode": "MII_CONFIG_INCOMPLETA",
                "connected": False,
                "message": "Faltan variables: " + ", ".join(missing),
            }
        try:
            # Prueba liviana: solicita la URL base. Algunos MII pueden devolver 401/403 si el endpoint base no expone contenido.
            self._request("/")
            return {"mode": "SAP_MII", "connected": True, "message": "Conexion HTTP a SAP MII disponible."}
        except Exception as exc:
            return {"mode": "SAP_MII", "connected": False, "message": f"No se pudo validar SAP MII: {exc}"}

    def get_production_rows(self) -> Tuple[List[Dict[str, Any]], str]:
        if not self.configured():
            return [], "CSV_SIMULADO"
        payload = self._request(self.production_query)
        rows = parse_mii_payload(payload)
        return normalize_production_rows(rows), "SAP_MII"

    def get_ticket_rows(self) -> Tuple[List[Dict[str, Any]], str]:
        if not self.configured():
            return [], "CSV_SIMULADO"
        payload = self._request(self.tickets_query)
        rows = parse_mii_payload(payload)
        return normalize_ticket_rows(rows), "SAP_MII"

    def _request(self, path_or_url: str) -> bytes:
        url = path_or_url if path_or_url.startswith("http") else self.base_url + "/" + path_or_url.lstrip("/")
        req = urllib.request.Request(url)
        if self.user or self.password:
            token = base64.b64encode(f"{self.user}:{self.password}".encode("utf-8")).decode("ascii")
            req.add_header("Authorization", f"Basic {token}")
        req.add_header("Accept", "application/json, text/json, application/xml, text/xml, */*")
        context = None if self.verify_ssl else ssl._create_unverified_context()
        try:
            with urllib.request.urlopen(req, timeout=20, context=context) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"HTTP {exc.code} en {url}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(str(exc.reason)) from exc


def parse_mii_payload(payload: bytes) -> List[Dict[str, Any]]:
    text = payload.decode("utf-8", errors="replace").strip()
    if not text:
        return []
    if text.startswith("{") or text.startswith("["):
        data = json.loads(text)
        return extract_rows_from_json(data)
    return extract_rows_from_xml(text)


def extract_rows_from_json(data: Any) -> List[Dict[str, Any]]:
    if isinstance(data, list):
        return [dict(x) for x in data if isinstance(x, dict)]
    if not isinstance(data, dict):
        return []
    for key in ("rows", "Rows", "data", "Data", "results", "Results"):
        if isinstance(data.get(key), list):
            return [dict(x) for x in data[key] if isinstance(x, dict)]
    rowsets = data.get("Rowsets") or data.get("rowsets")
    if isinstance(rowsets, dict):
        rowset = rowsets.get("Rowset") or rowsets.get("rowset")
        if isinstance(rowset, list) and rowset:
            rowset = rowset[0]
        if isinstance(rowset, dict):
            rows = rowset.get("Row") or rowset.get("row")
            if isinstance(rows, dict):
                return [rows]
            if isinstance(rows, list):
                return [dict(x) for x in rows if isinstance(x, dict)]
    return []


def extract_rows_from_xml(text: str) -> List[Dict[str, Any]]:
    root = ET.fromstring(text)
    rows: List[Dict[str, Any]] = []
    for row in root.findall(".//Row"):
        item: Dict[str, Any] = {}
        for child in list(row):
            tag = child.tag.split("}")[-1]
            item[tag] = child.text or ""
        rows.append(item)
    return rows


def first_value(row: Dict[str, Any], names: List[str], default: Any = "") -> Any:
    lowered = {str(k).lower(): v for k, v in row.items()}
    for name in names:
        if name.lower() in lowered:
            return lowered[name.lower()]
    return default


def to_int(value: Any, default: int = 0) -> int:
    try:
        return int(float(str(value).replace(",", ".")))
    except Exception:
        return default


def to_float(value: Any, default: float = 0.0) -> float:
    try:
        parsed = float(str(value).replace(",", "."))
        return parsed / 100 if parsed > 1.5 else parsed
    except Exception:
        return default


def normalize_production_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        planned = to_int(first_value(row, ["planned_units", "planned", "plan", "target_qty", "target", "PLAN_QTY"]))
        actual = to_int(first_value(row, ["actual_units", "actual", "good_qty", "produced_qty", "yield", "ACTUAL_QTY"]))
        item = {
            "date": first_value(row, ["date", "production_date", "day", "DATE"], ""),
            "shift": first_value(row, ["shift", "turno", "SHIFT"], ""),
            "line": first_value(row, ["line", "resource", "work_center", "machine", "LINE"], ""),
            "planned_units": planned,
            "actual_units": actual,
            "runtime_min": to_int(first_value(row, ["runtime_min", "runtime", "run_time", "RUN_MIN"])),
            "downtime_min": to_int(first_value(row, ["downtime_min", "downtime", "down_time", "DOWN_MIN"])),
            "scrap_units": to_int(first_value(row, ["scrap_units", "scrap", "reject_qty", "SCRAP_QTY"])),
            "main_stop_cause": first_value(row, ["main_stop_cause", "stop_cause", "downtime_reason", "REASON"], "Sin causa"),
            "scrap_cause": first_value(row, ["scrap_cause", "reject_reason", "quality_reason"], "Sin causa"),
            "oee": to_float(first_value(row, ["oee", "OEE"]), 0.0),
        }
        if not item["oee"] and planned:
            item["oee"] = actual / planned
        if planned > 0 and actual >= 0 and item["line"]:
            normalized.append(item)
    return normalized


def normalize_ticket_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        normalized.append({
            "ticket_id": first_value(row, ["ticket_id", "id", "notification", "order", "TICKET_ID"], "SIN-ID"),
            "line": first_value(row, ["line", "resource", "work_center", "machine", "LINE"], ""),
            "priority": first_value(row, ["priority", "prio", "PRIORITY"], "Media"),
            "symptom": first_value(row, ["symptom", "description", "short_text", "problem", "SYMPTOM"], ""),
            "suggested_action": first_value(row, ["suggested_action", "action", "recommendation", "SUGGESTED_ACTION"], "Revisar diagnostico y documentacion tecnica."),
        })
    return normalized
