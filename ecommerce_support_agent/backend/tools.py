import uuid
from pathlib import Path
from typing import Type
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
from backend.context import get_request_context
from backend.rag import retrieve_faq_context
from backend.storage import (
    get_user_orders,
    search_product_catalog,
    append_cart_item,
    find_recent_duplicate_ticket,
    log_escalation_ticket,
)
from backend.mailer import send_escalation_email


class FetchOrderInput(BaseModel):
    order_id: str = Field(
        default="",
        description="Optional specific Order ID (e.g., ORD-1001). Leave empty to fetch all past orders.",
    )


class FetchUserOrdersTool(BaseTool):
    name: str = "fetch_user_orders"
    description: str = (
        "Fetch existing order history and delivery status from orders_master.xlsx for the active user."
    )
    args_schema: Type[BaseModel] = FetchOrderInput

    def _run(self, order_id: str = "") -> str:
        ctx = get_request_context()
        orders = get_user_orders(user_id=ctx.user_id, order_id=order_id or None)
        if not orders:
            return f"No past orders found for {ctx.user_name} ({ctx.user_id})."
        return "\n".join(
            f"- {o['Order_ID']}: {o['Product_Name']} (Qty: {o['Quantity']}, INR {o['Total_Amount_INR']}) | "
            f"Status: {o['Status']} | Expected Delivery: {o['Expected_Delivery_Date']}"
            for o in orders
        )


class SearchProductInput(BaseModel):
    query: str = Field(
        ...,
        description="Product name, brand, category, or Product_ID (e.g., 'Sony headphones', 'Air Fryer', 'PROD-1005')",
    )


class SearchProductCatalogTool(BaseTool):
    name: str = "search_product_catalog"
    description: str = (
        "Search the 200-item products_catalog.xlsx for product price, availability, delivery time, "
        "quality rating, and cross-brand substitutes if out of stock."
    )
    args_schema: Type[BaseModel] = SearchProductInput

    def _run(self, query: str) -> str:
        items = search_product_catalog(query=query, max_results=6)
        if not items:
            return f"No products found matching '{query}' in products_catalog.xlsx."

        lines = []
        for p in items:
            base = (
                f"- [{p['Product_ID']}] {p['Product_Name']} (Brand: {p['Brand']}, Category: {p['Category']}) | "
                f"Price: INR {p['Price_INR']} | Availability: {p['Availability']} (Stock: {p['Stock_Qty']}) | "
                f"Delivery: {p['Delivery_Time']} | Quality Rating: {p['Quality_Rating']}/5.0 ({p['Review_Count']} reviews)"
            )
            if str(p["Availability"]).strip().lower() == "out of stock":
                base += (
                    f"\n  -> RECOMMENDED CROSS-BRAND SUBSTITUTE: [{p['Substitute_Product_ID']}] "
                    f"{p['Substitute_Product_Name']} (Brand: {p['Substitute_Brand']}) | "
                    f"Price: INR {p['Substitute_Price_INR']} | Rating: {p['Substitute_Rating']}/5.0"
                )
            lines.append(base)
        return "\n".join(lines)


class AddCartInput(BaseModel):
    product_query: str = Field(..., description="Exact Product_ID or Product_Name to add to cart")
    quantity: int = Field(default=1, description="Quantity to add (minimum 1)")
    is_substitute: bool = Field(
        default=False,
        description="True if the customer is accepting a cross-brand substitute",
    )
    original_requested_product: str = Field(
        default="",
        description="Original out-of-stock product name if is_substitute is True",
    )


class AddItemToCartTool(BaseTool):
    name: str = "add_item_to_cart"
    description: str = (
        "Check product stock in products_catalog.xlsx and append available items to Cart_Items in cart_queries.xlsx. "
        "If the requested item is Out of Stock, returns the cross-brand substitute so you can offer it to the customer."
    )
    args_schema: Type[BaseModel] = AddCartInput

    def _run(
        self,
        product_query: str,
        quantity: int = 1,
        is_substitute: bool = False,
        original_requested_product: str = "",
    ) -> str:
        ctx = get_request_context()
        res = append_cart_item(
            user_id=ctx.user_id,
            user_name=ctx.user_name,
            user_email=ctx.user_email,
            product_query=product_query,
            quantity=quantity,
            is_substitute=is_substitute,
            original_requested_product=original_requested_product,
        )
        if res["status"] != "added":
            return res["message"]

        e = res["entry"]
        return (
            f"Added to Cart ({e['Cart_Entry_ID']}): {e['Quantity']}x {e['Product_Name']} [{e['Product_ID']}] | "
            f"Unit Price: INR {e['Unit_Price_INR']} | Line Total: INR {e['Line_Total_INR']} | "
            f"Delivery: {e['Delivery_Time']} | Rating: {e['Quality_Rating']}/5.0 | Substitute: {e['Is_Substitute']}."
        )


class SearchFAQInput(BaseModel):
    query: str = Field(..., description="Customer policy question or keywords")


class SearchFAQTool(BaseTool):
    name: str = "search_faq_docs"
    description: str = "Retrieve relevant policy sections from uploaded FAQ documents using FAISS RAG."
    args_schema: Type[BaseModel] = SearchFAQInput

    def _run(self, query: str) -> str:
        return retrieve_faq_context(query)


class EscalateComplaintInput(BaseModel):
    order_id: str = Field(default="", description="Related Order ID if mentioned")
    issue_summary: str = Field(..., description="Clear summary of the customer's complaint")


class EscalateComplaintTool(BaseTool):
    name: str = "escalate_complaint_via_gmail"
    description: str = (
        "Check for duplicate tickets within 24 hours, log the complaint in escalations_log.xlsx, "
        "and send an escalation email via Gmail SMTP using the active dropdown user's email and attachment."
    )
    args_schema: Type[BaseModel] = EscalateComplaintInput

    def _run(self, order_id: str = "", issue_summary: str = "") -> str:
        ctx = get_request_context()
        existing = find_recent_duplicate_ticket(user_id=ctx.user_id, order_id=order_id or None)
        if existing:
            return (
                f"Duplicate Ticket Guardrail: Ticket {existing['Ticket_ID']} was already submitted on "
                f"{existing['Timestamp']} for this issue. Support will reply to {ctx.user_email}."
            )

        ticket_id = f"TKT-{uuid.uuid4().hex[:6].upper()}"
        success, status_msg = send_escalation_email(
            ticket_id=ticket_id,
            user_id=ctx.user_id,
            user_name=ctx.user_name,
            user_email=ctx.user_email,
            order_id=order_id,
            issue_summary=issue_summary,
            attachment_path=ctx.attachment_path,
        )
        if not success:
            return f"Escalation failed: {status_msg}"

        attachment_name = Path(ctx.attachment_path).name if ctx.attachment_path else "None"
        log_escalation_ticket(
            ticket_id=ticket_id,
            user_id=ctx.user_id,
            user_name=ctx.user_name,
            user_email=ctx.user_email,
            order_id=order_id,
            issue_summary=issue_summary,
            attachment_name=attachment_name,
        )
        return (
            f"Escalation Confirmed! Ticket ID: {ticket_id}. "
            f"Details and contact email ({ctx.user_email}) have been sent to support."
        )