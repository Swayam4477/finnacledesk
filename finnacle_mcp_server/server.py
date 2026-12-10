"""FinnacleDesk's MCP server, built with FastMCP.

Each @mcp.tool() function becomes a tool the AI model can ask for. The model sees
the tool's name, its description (the docstring) and its inputs (the parameters),
so write the description for the model: what the tool returns, and in what format.
"""

import csv
import json
import logging
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from mcp.server.fastmcp import Context, FastMCP
from pydantic import BaseModel, Field

import handbook_search

load_dotenv()  # this server runs in its own process, so it loads .env itself
logger = logging.getLogger(__name__)

mcp = FastMCP("finnacle")


def asker_id_from(ctx: Context) -> str | None:
    """Who is asking. The desk puts it in the request's _meta; the model never sees it.

    _meta is an object, not a dictionary, so read it with getattr().
    """
    return getattr(ctx.request_context.meta, "asker_id", None)


class SearchHandbookInput(BaseModel):
    """The checked input of search_handbook."""
    question: str = Field(min_length=1, max_length=500)


@mcp.tool()
def search_handbook(
    question: Annotated[str, Field(min_length=1, max_length=500,
                                   description="The Finance policy question, as plain text of 1 to 500 characters.")],
    ctx: Context,
) -> str:
    """Search the FinWorks Finance Policy handbook.

    Input: question, plain text of 1 to 500 characters, for example "What is the meal limit for Grade 3?".
    Returns: a JSON list of up to 5 passages, best match first. Each passage has rule_id
    (for example FIN-001), title, text, source, and score (0 to 1). Cite rule IDs only from these passages.
    """
    logger.info("search_handbook called by %s", asker_id_from(ctx))
    checked = SearchHandbookInput(question=question)
    return json.dumps(handbook_search.search(checked.question), ensure_ascii=False)


# Module 3a: add the get_my_expense_claims tool below this line.


class GetMyExpenseClaimsInput(BaseModel):
    """Empty input model - this tool takes no arguments."""
    pass


@mcp.tool()
def get_my_expense_claims(ctx: Context) -> str:
    """Get the expense claims of the employee who is asking.

    This tool takes no input. It returns the claims of the employee making the request.
    
    Returns: A JSON list of expense claims, sorted newest first (by expense_date descending).
    Each claim has these fields:
    - claim_id: The claim identifier (e.g., "EXP-0031")
    - employee_id: The employee who submitted the claim
    - expense_date: Date of the expense in YYYY-MM-DD format
    - vendor: The vendor or merchant name
    - category: Expense category (e.g., "meal", "local_conveyance", "client_entertainment")
    - amount: Amount in rupees as an integer (e.g., 4200)
    - status: Claim status (e.g., "approved", "pending")
    - decided_by: Who approved/rejected the claim, or empty string if pending
    - submitted_on: Date the claim was submitted in YYYY-MM-DD format
    
    The tool accepts no input parameters. It automatically returns claims for the requesting employee.
    """
    # Step 3: Extract and validate asker identity
    asker_id = asker_id_from(ctx)
    if not asker_id:
        raise ValueError("No asker_id in request metadata")
    
    # Step 4: Read the CSV file fresh on each invocation
    csv_path = Path(__file__).parent.parent / "data" / "expense_claims.csv"
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        all_claims = list(reader)
    
    # Validate CSV has required fields (detect malformed structure early)
    required_fields = {
        "claim_id", "employee_id", "expense_date", "vendor", "category",
        "amount", "status", "decided_by", "submitted_on"
    }
    if all_claims and not required_fields.issubset(all_claims[0].keys()):
        missing = required_fields - set(all_claims[0].keys())
        raise ValueError(f"CSV missing required fields: {missing}")
    
    # Step 5: Filter claims by employee_id
    matching_claims = [
        claim for claim in all_claims 
        if claim["employee_id"] == asker_id
    ]
    
    # Step 6: Convert and preserve all nine fields
    claims = []
    for claim in matching_claims:
        claims.append({
            "claim_id": claim["claim_id"],
            "employee_id": claim["employee_id"],
            "expense_date": claim["expense_date"],
            "vendor": claim["vendor"],
            "category": claim["category"],
            "amount": int(claim["amount"]),
            "status": claim["status"],
            "decided_by": claim["decided_by"],  # Preserve empty string if empty
            "submitted_on": claim["submitted_on"],
        })
    
    # Step 7: Sort by expense_date descending (newest first)
    claims.sort(key=lambda c: c["expense_date"], reverse=True)
    
    # Step 8: Log the call
    logger.info("get_my_expense_claims called by %s, returned %d claims", asker_id, len(claims))
    
    # Step 9: Return JSON
    return json.dumps(claims, ensure_ascii=False)

