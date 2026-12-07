import uuid
from datetime import datetime, timedelta
import pandas as pd
import openpyxl
from backend.config import ORDERS_XLSX, PRODUCTS_XLSX, CART_XLSX, ESCALATIONS_XLSX
from backend.data_init import initialize_all_data


def get_user_orders(user_id: str, order_id: str | None = None) -> list[dict]:
    """Read orders_master.xlsx scoped strictly to the active dropdown user_id."""
    initialize_all_data()
    df = pd.read_excel(ORDERS_XLSX, engine="openpyxl")
    scoped = df[df["User_ID"].str.upper() == user_id.strip().upper()]

    if order_id:
        scoped = scoped[scoped["Order_ID"].str.upper() == order_id.strip().upper()]

    return scoped.to_dict(orient="records")


def search_product_catalog(query: str, max_results: int = 8) -> list[dict]:
    """Search products_catalog.xlsx by product name, brand, category, or Product_ID."""
    if not PRODUCTS_XLSX.exists():
        return []

    df = pd.read_excel(PRODUCTS_XLSX, sheet_name="Product_Catalog", engine="openpyxl")
    tokens = [t.strip().lower() for t in query.split() if len(t.strip()) > 1]
    if not tokens:
        return df.head(max_results).to_dict(orient="records")

    def score_row(row) -> int:
        haystack = (
            f"{row['Product_ID']} {row['Category']} {row['Brand']} {row['Product_Name']}"
        ).lower()
        return sum(1 for tok in tokens if tok in haystack)

    df["_score"] = df.apply(score_row, axis=1)
    matched = df[df["_score"] > 0].sort_values(
        by=["_score", "Quality_Rating"], ascending=[False, False]
    )
    return matched.drop(columns=["_score"]).head(max_results).to_dict(orient="records")


def append_cart_item(
    user_id: str,
    user_name: str,
    user_email: str,
    product_query: str,
    quantity: int = 1,
    is_substitute: bool = False,
    original_requested_product: str = "",
) -> dict:
    """Validate availability in products_catalog.xlsx and append to Cart_Items in cart_queries.xlsx."""
    qty = max(1, int(quantity))
    matches = search_product_catalog(product_query, max_results=3)

    if not matches:
        return {
            "status": "not_found",
            "message": f"No product matching '{product_query}' was found in the catalog.",
        }

    product = matches[0]
    if str(product["Availability"]).strip().lower() == "out of stock" or int(product["Stock_Qty"]) <= 0:
        return {
            "status": "out_of_stock",
            "product": product,
            "message": (
                f"'{product['Product_Name']}' ({product['Product_ID']}) is currently Out of Stock "
                f"(Delivery: {product['Delivery_Time']}, Rating: {product['Quality_Rating']}/5). "
                f"Available Cross-Brand Substitute: '{product['Substitute_Product_Name']}' "
                f"by {product['Substitute_Brand']} ({product['Substitute_Product_ID']}) at "
                f"INR {product['Substitute_Price_INR']} (Rating: {product['Substitute_Rating']}/5)."
            ),
        }

    unit_price = float(product["Price_INR"])
    line_total = round(unit_price * qty, 2)
    entry_id = f"CART-{uuid.uuid4().hex[:6].upper()}"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    row_values = [
        entry_id,
        timestamp,
        user_id,
        user_name,
        user_email,
        product["Product_ID"],
        product["Product_Name"],
        product["Brand"],
        qty,
        unit_price,
        line_total,
        product["Delivery_Time"],
        "Yes" if is_substitute else "No",
        original_requested_product or ("N/A" if not is_substitute else product_query),
        "In Cart",
    ]

    wb = openpyxl.load_workbook(CART_XLSX)
    ws = wb["Cart_Items"]
    next_row = 2
    while ws.cell(row=next_row, column=1).value is not None:
        next_row += 1

    for col_idx, val in enumerate(row_values, start=1):
        ws.cell(row=next_row, column=col_idx, value=val)

    wb.save(CART_XLSX)

    return {
        "status": "added",
        "entry": {
            "Cart_Entry_ID": entry_id,
            "Timestamp": timestamp,
            "Product_ID": product["Product_ID"],
            "Product_Name": product["Product_Name"],
            "Brand": product["Brand"],
            "Quantity": qty,
            "Unit_Price_INR": unit_price,
            "Line_Total_INR": line_total,
            "Delivery_Time": product["Delivery_Time"],
            "Quality_Rating": product["Quality_Rating"],
            "Is_Substitute": "Yes" if is_substitute else "No",
        },
    }


def get_user_cart(user_id: str) -> list[dict]:
    """Fetch active user's cart entries from Cart_Items sheet."""
    if not CART_XLSX.exists():
        return []
    df = pd.read_excel(CART_XLSX, sheet_name="Cart_Items", engine="openpyxl")
    df = df.dropna(subset=["Cart_Entry_ID"])
    if df.empty:
        return []
    scoped = df[df["User_ID"].astype(str).str.upper() == user_id.strip().upper()]
    return scoped.to_dict(orient="records")


def find_recent_duplicate_ticket(
    user_id: str, order_id: str | None = None, hours: int = 24
) -> dict | None:
    """Guardrail: Prevent duplicate escalation emails for the same user/order within 24 hours."""
    initialize_all_data()
    df = pd.read_excel(ESCALATIONS_XLSX, engine="openpyxl")
    if df.empty:
        return None

    df["Timestamp_dt"] = pd.to_datetime(df["Timestamp"], errors="coerce")
    cutoff = datetime.now() - timedelta(hours=hours)

    matches = df[
        (df["User_ID"].str.upper() == user_id.strip().upper())
        & (df["Timestamp_dt"] >= cutoff)
    ]

    if order_id:
        matches = matches[
            matches["Order_ID"].fillna("").str.upper() == order_id.strip().upper()
        ]

    if matches.empty:
        return None

    return matches.iloc[-1].drop(labels=["Timestamp_dt"]).to_dict()


def log_escalation_ticket(
    ticket_id: str,
    user_id: str,
    user_name: str,
    user_email: str,
    order_id: str,
    issue_summary: str,
    attachment_name: str = "",
) -> dict:
    """Record a dispatched escalation in escalations_log.xlsx."""
    initialize_all_data()
    df = pd.read_excel(ESCALATIONS_XLSX, engine="openpyxl")

    new_row = {
        "Ticket_ID": ticket_id,
        "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "User_ID": user_id,
        "User_Name": user_name,
        "User_Email": user_email,
        "Order_ID": order_id or "N/A",
        "Issue_Summary": issue_summary,
        "Attachment_Name": attachment_name or "None",
        "Status": "Escalated via Gmail",
    }
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    df.to_excel(ESCALATIONS_XLSX, index=False, engine="openpyxl")
    return new_row