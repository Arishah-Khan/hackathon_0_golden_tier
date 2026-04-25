"""Odoo MCP Server - Gold Tier

Integrates Odoo Community via XML-RPC API.
Uses FastMCP + @mcp.tool for clean tool definitions.

Config (env vars in .mcp.json):
  ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD
"""

import json
import os
import xmlrpc.client
from datetime import datetime, timedelta
from typing import Any

from fastmcp import FastMCP

# ─── Odoo Connection ──────────────────────────────────────────────────────────

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "mycompany")
ODOO_USER = os.getenv("ODOO_USER", "arishahsanaullah78@gmail.com")
ODOO_PASSWORD = os.getenv("ODOO_PASSWORD", "admin123")

mcp = FastMCP("odoo-mcp")


class OdooClient:
    """XML-RPC client for Odoo."""

    def __init__(self):
        self.url = ODOO_URL
        self.db = ODOO_DB
        self.user = ODOO_USER
        self.password = ODOO_PASSWORD
        self.uid = None

    def authenticate(self) -> int:
        common = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/common")
        self.uid = common.authenticate(self.db, self.user, self.password, {})
        if not self.uid:
            raise Exception("Odoo authentication failed. Check credentials.")
        return self.uid

    def call(self, model: str, method: str, args: list, kwargs: dict = None) -> Any:
        if not self.uid:
            self.authenticate()
        models = xmlrpc.client.ServerProxy(f"{self.url}/xmlrpc/2/object")
        return models.execute_kw(
            self.db, self.uid, self.password,
            model, method, args, kwargs or {}
        )

    def get_customers(self, limit: int = 20) -> list:
        return self.call(
            "res.partner", "search_read",
            [[["customer_rank", ">", 0]]],
            {"fields": ["name", "email", "phone", "customer_rank", "total_invoiced"], "limit": limit}
        )

    def create_customer(self, name: str, email: str = "", phone: str = "") -> int:
        return self.call("res.partner", "create", [{
            "name": name, "customer_rank": 1, "email": email, "phone": phone
        }])

    def get_invoices(self, state: str = "all", limit: int = 20) -> list:
        domain = [["move_type", "=", "out_invoice"]]
        if state != "all":
            domain.append(["state", "=", state if state != "paid" else "posted"])
            if state == "paid":
                domain.append(["payment_state", "=", "paid"])
        return self.call(
            "account.move", "search_read", [domain],
            {
                "fields": ["name", "partner_id", "invoice_date", "invoice_date_due",
                           "amount_total", "amount_residual", "state", "payment_state"],
                "limit": limit, "order": "invoice_date desc"
            }
        )

    def create_invoice(self, customer_name: str, amount: float,
                       description: str, due_days: int = 30) -> dict:
        partners = self.call(
            "res.partner", "search_read",
            [[["name", "ilike", customer_name], ["customer_rank", ">", 0]]],
            {"fields": ["id", "name"], "limit": 1}
        )
        if not partners:
            partner_id = self.create_customer(customer_name)
            partner_name = customer_name
        else:
            partner_id = partners[0]["id"]
            partner_name = partners[0]["name"]

        today = datetime.now().strftime("%Y-%m-%d")
        due_date = (datetime.now() + timedelta(days=due_days)).strftime("%Y-%m-%d")

        # Get user's company to filter accounts correctly
        user_info = self.call("res.users", "read", [[self.uid]], {"fields": ["company_id"]})[0]
        company_id = user_info["company_id"][0]

        accounts = self.call(
            "account.account", "search_read",
            [[["account_type", "=", "income"], ["deprecated", "=", False], ["company_id", "=", company_id]]],
            {"fields": ["id", "name"], "limit": 1}
        )
        if not accounts:
            raise Exception("No income account found in Odoo. Configure chart of accounts.")

        invoice_id = self.call("account.move", "create", [{
            "move_type": "out_invoice",
            "partner_id": partner_id,
            "company_id": company_id,
            "invoice_date": today,
            "invoice_date_due": due_date,
            "invoice_line_ids": [(0, 0, {
                "name": description,
                "quantity": 1.0,
                "price_unit": amount,
                "account_id": accounts[0]["id"],
            })]
        }])
        return {"invoice_id": invoice_id, "customer": partner_name,
                "amount": amount, "due_date": due_date, "status": "draft"}

    def confirm_invoice(self, invoice_id: int) -> bool:
        self.call("account.move", "action_post", [[invoice_id]])
        return True

    def get_overdue_invoices(self) -> list:
        today = datetime.now().strftime("%Y-%m-%d")
        return self.call(
            "account.move", "search_read",
            [[["move_type", "=", "out_invoice"], ["state", "=", "posted"],
              ["payment_state", "!=", "paid"], ["invoice_date_due", "<", today]]],
            {"fields": ["name", "partner_id", "invoice_date_due", "amount_total", "amount_residual"],
             "order": "invoice_date_due asc"}
        )

    def get_payments(self, limit: int = 20) -> list:
        return self.call(
            "account.payment", "search_read",
            [[["payment_type", "=", "inbound"], ["state", "=", "posted"]]],
            {"fields": ["name", "partner_id", "amount", "date", "state"],
             "limit": limit, "order": "date desc"}
        )

    def get_financial_summary(self, period_days: int = 30) -> dict:
        start_date = (datetime.now() - timedelta(days=period_days)).strftime("%Y-%m-%d")
        today = datetime.now().strftime("%Y-%m-%d")
        invoices = self.call(
            "account.move", "search_read",
            [[["move_type", "=", "out_invoice"], ["state", "=", "posted"],
              ["invoice_date", ">=", start_date]]],
            {"fields": ["amount_total", "amount_residual", "payment_state"]}
        )
        total_invoiced = sum(inv["amount_total"] for inv in invoices)
        total_paid = sum(inv["amount_total"] for inv in invoices if inv["payment_state"] == "paid")
        total_outstanding = sum(inv["amount_residual"] for inv in invoices)
        overdue = self.get_overdue_invoices()
        total_overdue = sum(inv["amount_residual"] for inv in overdue)
        customer_count = self.call("res.partner", "search_count", [[["customer_rank", ">", 0]]])
        return {
            "period": f"{start_date} to {today}",
            "total_invoiced": round(total_invoiced, 2),
            "total_paid": round(total_paid, 2),
            "total_outstanding": round(total_outstanding, 2),
            "total_overdue": round(total_overdue, 2),
            "invoice_count": len(invoices),
            "overdue_invoice_count": len(overdue),
            "customer_count": customer_count,
            "collection_rate": round((total_paid / total_invoiced * 100) if total_invoiced > 0 else 0, 1)
        }

    def get_weekly_report(self) -> dict:
        this_week = self.get_financial_summary(7)
        last_month = self.get_financial_summary(30)
        overdue = self.get_overdue_invoices()
        recent_invoices = self.get_invoices(limit=10)
        overdue_list = [
            {"invoice": inv["name"],
             "customer": inv["partner_id"][1] if inv["partner_id"] else "Unknown",
             "due_date": inv["invoice_date_due"],
             "amount": inv["amount_residual"]}
            for inv in overdue[:5]
        ]
        return {
            "generated_at": datetime.now().isoformat(),
            "this_week": this_week,
            "last_30_days": last_month,
            "top_overdue": overdue_list,
            "recent_invoices": recent_invoices[:5]
        }


client = OdooClient()


# ─── Tools ───────────────────────────────────────────────────────────────────

@mcp.tool()
def odoo_get_customers(limit: int = 20) -> str:
    """Get list of customers from Odoo"""
    try:
        return json.dumps(client.get_customers(limit), indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_create_customer(name: str, email: str = "", phone: str = "") -> str:
    """Create a new customer in Odoo"""
    try:
        cid = client.create_customer(name, email, phone)
        return json.dumps({"success": True, "customer_id": cid, "name": name})
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_get_invoices(state: str = "all", limit: int = 20) -> str:
    """Get invoices from Odoo. Filter by state: draft, posted, paid, all"""
    try:
        return json.dumps(client.get_invoices(state, limit), indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_create_invoice(customer_name: str, amount: float, description: str, due_days: int = 30) -> str:
    """Create a new invoice in Odoo (creates as draft, requires confirmation)"""
    try:
        result = client.create_invoice(customer_name, amount, description, due_days)
        return json.dumps(result, indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_confirm_invoice(invoice_id: int) -> str:
    """Confirm/post a draft invoice in Odoo"""
    try:
        client.confirm_invoice(invoice_id)
        return json.dumps({"success": True, "invoice_id": invoice_id, "status": "posted"})
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_get_overdue_invoices() -> str:
    """Get all overdue unpaid invoices from Odoo"""
    try:
        return json.dumps(client.get_overdue_invoices(), indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_get_payments(limit: int = 20) -> str:
    """Get recent payments received in Odoo"""
    try:
        return json.dumps(client.get_payments(limit), indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_get_financial_summary(period_days: int = 30) -> str:
    """Get financial summary (revenue, paid, outstanding, overdue) for a period"""
    try:
        return json.dumps(client.get_financial_summary(period_days), indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_get_weekly_report() -> str:
    """Get comprehensive weekly accounting report for CEO briefing"""
    try:
        return json.dumps(client.get_weekly_report(), indent=2, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


if __name__ == "__main__":
    mcp.run(transport="stdio")
