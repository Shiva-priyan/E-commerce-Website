from crewai import Agent, Crew, LLM, Process, Task
from backend.config import OPENAI_API_KEY, OPENAI_MODEL_NAME
from backend.context import get_request_context
from backend.tools import (
    FetchUserOrdersTool,
    SearchProductCatalogTool,
    AddItemToCartTool,
    SearchFAQTool,
    EscalateComplaintTool,
)


def _get_llm() -> LLM:
    return LLM(
        model=OPENAI_MODEL_NAME,
        api_key=OPENAI_API_KEY,
        temperature=0.2,
        timeout=30,
        max_retries=1,
    )


async def execute_support_crew(message: str) -> dict:
    """Async sequential multi-agent workflow: Catalog/Order Agent -> Support/Escalation Agent."""
    ctx = get_request_context()
    llm = _get_llm()

    order_agent = Agent(
        role="Order & Product Catalog Specialist",
        goal=(
            "Handle product searches, availability/rating/delivery checks, cross-brand substitutes, "
            "cart additions, and past order lookups for the active user."
        ),
        backstory=(
            "You handle transactional product, cart, and order requests using search_product_catalog, "
            "add_item_to_cart, and fetch_user_orders. Always check availability, price, delivery time, "
            "and quality rating before adding items. If Out of Stock, recommend the cross-brand substitute. "
            "If the customer query is purely a policy FAQ or complaint escalation, pass it forward without "
            "unnecessary tool calls."
        ),
        tools=[FetchUserOrdersTool(), SearchProductCatalogTool(), AddItemToCartTool()],
        llm=llm,
        allow_delegation=False,
        max_iter=3,
        verbose=False,
    )

    support_agent = Agent(
        role="Customer Support & Escalation Specialist",
        goal=(
            "Answer policy questions using uploaded FAQ RAG documents, escalate complaints via Gmail SMTP, "
            "and deliver the final customer-ready response."
        ),
        backstory=(
            "You resolve policy questions via search_faq_docs and escalate complaints/damaged/delayed "
            "orders via escalate_complaint_via_gmail immediately using the active session user's email. "
            "Combine any product/cart/order findings from the Order Specialist into a single clear, "
            "polite customer response."
        ),
        tools=[SearchFAQTool(), EscalateComplaintTool()],
        llm=llm,
        allow_delegation=False,
        max_iter=3,
        verbose=False,
    )

    order_task = Task(
        description=(
            f"Active User: {ctx.user_name} ({ctx.user_id})\n"
            f"Customer Query: {message}\n\n"
            "If the query asks about products, stock, ratings, delivery times, cart additions, or past orders, "
            "use your tools to retrieve/update the exact details. Otherwise, note 'No product/order action needed'."
        ),
        expected_output="Exact product catalog specs, cart confirmation, order status, or 'No product/order action needed'.",
        agent=order_agent,
    )

    final_task = Task(
        description=(
            f"Active User: {ctx.user_name} ({ctx.user_id}) | Attachment Provided: {'Yes' if ctx.attachment_path else 'No'}\n"
            f"Customer Query: {message}\n\n"
            "1. If the query asks about store/return/shipping/warranty/payment/security policies, use search_faq_docs.\n"
            "2. If the user has a complaint, damaged/delayed order, or asks for escalation, call escalate_complaint_via_gmail immediately.\n"
            "3. Synthesize the final customer-ready response incorporating any findings from the previous task."
        ),
        expected_output="A concise, accurate, customer-ready reply answering all parts of the user's request.",
        agent=support_agent,
        context=[order_task],
    )

    crew = Crew(
        agents=[order_agent, support_agent],
        tasks=[order_task, final_task],
        process=Process.sequential,
        verbose=False,
    )

    result = await crew.kickoff_async()
    return {
        "reply": str(result),
        "orchestrator": "Order Specialist -> Support & Escalation Specialist",
    }