
# AI-assisted

import csv
import re
from pathlib import Path
from datetime import datetime

from rag import PolicySearch


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order",
            "description": "Look up one order: items, amount, status and how late it was.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"}
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_pincode",
            "description": "Check whether a delivery pincode is serviceable.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pincode": {"type": "string"}
                },
                "required": ["pincode"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_policy",
            "description": "Search the restaurant policy documents.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_refund",
            "description": "Calculate an eligible refund.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "reason": {
                        "type": "string",
                        "enum": ["late", "quality", "wrong_item"]
                    }
                },
                "required": ["order_id", "reason"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "issue_refund",
            "description": "Issue an approved refund.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "amount": {"type": "integer"}
                },
                "required": ["order_id", "amount"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Escalate a customer issue to a human supervisor.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "summary": {"type": "string"}
                },
                "required": ["order_id", "summary"]
            }
        }
    }
]


class Toolbox:

    def __init__(self, data_dir="data", docs_dir="docs"):
        data_dir = Path(data_dir)

        self.orders = {}

        with open(data_dir / "orders.csv", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                order_id = row["order_id"].strip().upper()
                row["amount"] = int(row["amount"])
                self.orders[order_id] = row

        self.zones = {}

        with open(data_dir / "zones.csv", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                self.zones[row["pincode"]] = row

        self.search = PolicySearch(docs_dir)
        self.refunds = []
        self.escalations = []

    def get_order(self, order_id):
        order_id = order_id.strip().upper()

        if order_id not in self.orders:
            return {"error": f"order {order_id} not found"}

        order = self.orders[order_id]
        late_minutes = None

        if order["delivered_time"]:
            promised = datetime.strptime(
                order["promised_time"], "%H:%M"
            )
            delivered = datetime.strptime(
                order["delivered_time"], "%H:%M"
            )

            late_minutes = int(
                (delivered - promised).total_seconds() / 60
            )

        return {
            "order_id": order_id,
            "customer_id": order["customer_id"],
            "items": order["items"],
            "amount": order["amount"],
            "status": order["status"],
            "promised_time": order["promised_time"],
            "delivered_time": order["delivered_time"] or None,
            "late_minutes": late_minutes
        }

    def check_pincode(self, pincode):
        if not re.fullmatch(r"\d{6}", pincode):
            return {"error": "pincode must have 6 digits"}

        zone = self.zones.get(pincode)

        if zone is None:
            return {
                "pincode": pincode,
                "area": None,
                "serviceable": False,
                "delivery_fee": None
            }

        serviceable = zone["serviceable"].lower() == "yes"

        return {
            "pincode": pincode,
            "area": zone["area"],
            "serviceable": serviceable,
            "delivery_fee": (
                int(zone["delivery_fee"]) if serviceable else None
            )
        }

    def search_policy(self, query):
        results = self.search.search(query, k=3)

        return {
            "query": query,
            "results": results
        }

    def calculate_refund(self, order_id, reason):
        order_id = order_id.strip().upper()

        if order_id not in self.orders:
            return {"error": f"order {order_id} not found"}

        if reason not in ["late", "quality", "wrong_item"]:
            return {
                "error": "reason must be one of: late, quality, wrong_item"
            }

        order = self.orders[order_id]

        if order["status"] != "Delivered":
            return {
                "error": f"order {order_id} cannot be refunded because it is not delivered"
            }

        if any(r["order_id"] == order_id for r in self.refunds):
            return {"error": f"order {order_id} already refunded"}

        if reason == "late":
            details = self.get_order(order_id)
            minutes = details["late_minutes"]

            if minutes is None or minutes < 30:
                return {
                    "order_id": order_id,
                    "reason": reason,
                    "percent": 0,
                    "refund": 0,
                    "needs_approval": False
                }

            percent = 25 if minutes < 60 else 50

        elif reason == "quality":
            percent = 50

        else:
            percent = 100

        amount = round(order["amount"] * percent / 100)

        return {
            "order_id": order_id,
            "reason": reason,
            "percent": percent,
            "refund": amount,
            "needs_approval": amount > 300
        }

    def issue_refund(self, order_id, amount):
        order_id = order_id.strip().upper()

        if not isinstance(amount, int) or isinstance(amount, bool):
            return {"error": "argument amount must be integer"}

        if order_id not in self.orders:
            return {"error": f"order {order_id} not found"}

        order = self.orders[order_id]

        if order["status"] != "Delivered":
            return {"error": "only delivered orders can be refunded"}

        if any(r["order_id"] == order_id for r in self.refunds):
            return {"error": f"order {order_id} already refunded"}

        if amount < 0 or amount > order["amount"]:
            return {"error": "invalid refund amount"}

        if amount > 300:
            return {"error": "refund needs supervisor approval"}

        refund_id = f"RF-{order_id}"

        self.refunds.append({
            "order_id": order_id,
            "amount": amount,
            "refund_id": refund_id
        })

        return {
            "success": True,
            "order_id": order_id,
            "amount": amount,
            "refund_id": refund_id
        }

    def escalate_to_human(self, order_id, summary):
        order_id = order_id.strip().upper()

        ticket = f"ESC-{len(self.escalations) + 1:03d}"

        result = {
            "ticket": ticket,
            "order_id": order_id,
            "message": summary
        }

        self.escalations.append(result)

        return result

    def call(self, name, arguments):
        functions = {
            "get_order": {"order_id": str},
            "check_pincode": {"pincode": str},
            "search_policy": {"query": str},
            "calculate_refund": {
                "order_id": str,
                "reason": str
            },
            "issue_refund": {
                "order_id": str,
                "amount": int
            },
            "escalate_to_human": {
                "order_id": str,
                "summary": str
            }
        }

        if name not in functions:
            return {"error": f"unknown tool: {name}"}

        if not isinstance(arguments, dict):
            return {"error": "arguments are not a valid JSON object"}

        schema = functions[name]

        for key in arguments:
            if key not in schema:
                return {"error": f"unexpected argument: {key}"}

        for key, expected_type in schema.items():
            if key not in arguments:
                return {"error": f"missing argument: {key}"}

            value = arguments[key]

            if not isinstance(value, expected_type) or (
                expected_type == int and isinstance(value, bool)
            ):
                message = "integer" if expected_type == int else "string"
                return {
                    "error": f"argument {key} must be {message}"
                }

        try:
            return getattr(self, name)(**arguments)
        except Exception as error:
            return {"error": f"tool failed: {type(error).__name__}"}
