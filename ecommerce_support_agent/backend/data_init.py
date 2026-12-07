import pandas as pd
from backend.config import (
    ORDERS_XLSX,
    CART_XLSX,
    ESCALATIONS_XLSX,
    FAQ_DIR,
    DEFAULT_USERS,
)


def init_orders_master() -> None:
    """Create hardcoded master orders Excel mapped across the 10 default users."""
    if ORDERS_XLSX.exists():
        return

    sample_orders = [
        ("ORD-1001", 0, "Wireless Mechanical Keyboard", 1, 4500, "Delivered", "2026-11-28"),
        ("ORD-1002", 0, "USB-C Docking Station", 1, 3200, "In Transit", "2026-12-09"),
        ("ORD-1003", 1, "Noise Cancelling Headphones", 1, 8999, "Delivered", "2026-11-30"),
        ("ORD-1004", 1, "Ergonomic Laptop Stand", 1, 1499, "Processing", "2026-12-11"),
        ("ORD-1005", 2, "27-inch 4K IPS Monitor", 1, 24500, "Delayed", "2026-12-05"),
        ("ORD-1006", 2, "HDMI 2.1 Braided Cable", 2, 799, "Delivered", "2026-11-25"),
        ("ORD-1007", 3, "Smart Fitness Watch", 1, 5499, "Delivered", "2026-12-01"),
        ("ORD-1008", 4, "Portable SSD 1TB", 1, 7200, "Shipped", "2026-12-08"),
        ("ORD-1009", 4, "Laptop Sleeve 14-inch", 1, 999, "Delivered", "2026-11-20"),
        ("ORD-1010", 5, "Bluetooth Gaming Mouse", 1, 2899, "Delivered", "2026-12-02"),
        ("ORD-1011", 6, "1080p HD Webcam", 1, 3100, "Cancelled", "2026-11-29"),
        ("ORD-1012", 7, "Desk Mat XL", 1, 899, "Delivered", "2026-12-03"),
        ("ORD-1013", 8, "65W GaN Fast Charger", 2, 2499, "Shipped", "2026-12-08"),
        ("ORD-1014", 9, "Studio Condenser Microphone", 1, 6400, "Processing", "2026-12-12"),
    ]

    rows = []
    for order_id, user_idx, item, qty, amount, status, delivery_date in sample_orders:
        user = DEFAULT_USERS[user_idx]
        rows.append(
            {
                "Order_ID": order_id,
                "User_ID": user["user_id"],
                "User_Name": user["user_name"],
                "User_Email": user["user_email"],
                "Product_Name": item,
                "Quantity": qty,
                "Total_Amount_INR": amount,
                "Status": status,
                "Expected_Delivery_Date": delivery_date,
            }
        )

    df = pd.DataFrame(rows)
    df.to_excel(ORDERS_XLSX, index=False, engine="openpyxl")


def init_dynamic_sheets() -> None:
    """Create empty cart_queries.xlsx and escalations_log.xlsx if they do not exist."""
    if not CART_XLSX.exists():
        cart_cols = [
            "Timestamp",
            "User_ID",
            "User_Name",
            "User_Email",
            "Product_Name",
            "Quantity",
        ]
        pd.DataFrame(columns=cart_cols).to_excel(CART_XLSX, index=False, engine="openpyxl")

    if not ESCALATIONS_XLSX.exists():
        esc_cols = [
            "Ticket_ID",
            "Timestamp",
            "User_ID",
            "User_Name",
            "User_Email",
            "Order_ID",
            "Issue_Summary",
            "Attachment_Name",
            "Status",
        ]
        pd.DataFrame(columns=esc_cols).to_excel(
            ESCALATIONS_XLSX, index=False, engine="openpyxl"
        )


def init_faq_docs() -> None:
    """Create default store policy FAQ markdown file for Support Agent lookup."""
    faq_file = FAQ_DIR / "store_policies.md"
    if faq_file.exists():
        return

    content = """# E-Commerce Store Policies & FAQs

## 1. Shipping & Delivery
- Standard delivery takes 3 to 5 business days across metro cities.
- Orders marked **Processing** ship within 24 hours.
- If an order status is **Delayed** past its Expected Delivery Date, customers may request a priority escalation to logistics support.

## 2. Returns & Refunds
- Unused items in original packaging can be returned within **7 days** of delivery.
- Damaged, defective, or wrong items delivered are eligible for free replacement or full refund—please attach a photo or invoice proof if raising a complaint.
- Refunds are processed back to the original payment method within 5–7 business days after pickup.

## 3. Order Cancellations & Modifications
- Orders in **Processing** status can be cancelled immediately.
- Once an order moves to **Shipped** or **In Transit**, cancellation is no longer self-service and requires human support escalation.

## 4. When to Escalate to Human Support
- Damaged or missing items on arrival.
- Delayed shipments past the expected delivery date.
- Billing discrepancies, failed refunds, or explicit customer requests to speak with a human agent.
"""
    faq_file.write_text(content, encoding="utf-8")


def initialize_all_data() -> None:
    init_orders_master()
    init_dynamic_sheets()
    init_faq_docs()


if __name__ == "__main__":
    initialize_all_data()
    print("All Excel databases and FAQ documents initialized.")