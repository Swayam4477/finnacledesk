"""Module 4: the claim decision, in plain Python. No AI call, no files, no database.

claim_decision.py (given) gathers everything this function needs and calls it.
"""

from datetime import date


def decide_claim(claim: dict, rules: dict, earlier_claims: list[dict], today: date) -> dict:
    """Decide one confirmed claim with three rules.

    claim: employee_id, grade (a text such as "3", or "" if unknown), vendor,
           expense_date (YYYY-MM-DD), amount (rupees, a number).
    rules: {"meal_limit": {"1": 1500.0, "2": 2000.0, "3": 2500.0}, "max_age_days": 30}
    earlier_claims: this employee's claims already on file, each with vendor and expense_date.
    today: the course's business date.

    The three rules, in this order:
    - FIN-001 meal limit: amount at or under the limit for the employee's grade passes.
    - FIN-003 deadline: an expense at most max_age_days old passes (30 days passes, 31 fails).
    - FIN-008 duplicate: refused if an earlier claim has the same vendor and date. Vendors match
      ignoring capitals and extra spaces ("Cafe  Aroma" is "CAFE AROMA"). Build a set of
      (vendor, date) pairs from earlier_claims, so each check is one lookup.

    Return {"decision": ..., "decided_by": ..., "checks": [...]}:
    - "refused" with decided_by "FIN-008" if a duplicate, else "FIN-003" if past the deadline;
    - "approved" with decided_by "AUTO-001" only if all three rules pass;
    - otherwise "manager_review" with decided_by "" (for example over the meal limit, or no
      limit known for the grade): anything not clearly fine goes to a person, never to approval.
    Each check is {"rule_id": ..., "name": ..., "checked": "<what was compared>", "passed": True/False}.
    """
    def _normalize_vendor(vendor: str) -> str:
        """Normalize vendor name: strip, collapse spaces, uppercase."""
        return " ".join(vendor.split()).upper()
    
    def _rupees(amount: float) -> str:
        """Format amount as whole rupees with commas and rupee symbol."""
        return f"₹{amount:,.0f}" if float(amount).is_integer() else f"₹{amount:,.2f}"
    
    # Parse the expense date
    expense_date = date.fromisoformat(claim["expense_date"])
    
    # Build set of normalized (vendor, date) pairs from earlier claims
    earlier_set = set()
    for earlier in earlier_claims:
        norm_vendor = _normalize_vendor(earlier["vendor"])
        earlier_date = date.fromisoformat(earlier["expense_date"])
        earlier_set.add((norm_vendor, earlier_date))
    
    checks = []
    
    # FIN-001: Meal limit check
    grade = claim.get("grade")
    limit = rules["meal_limit"].get(grade) if grade else None
    
    if limit is None:
        fin001_passed = False
        fin001_checked = f"grade {grade or 'unknown'}: no meal limit found in rules"
    else:
        amount = claim["amount"]
        fin001_passed = amount <= limit
        fin001_checked = f"{_rupees(amount)} against the grade {grade} limit of {_rupees(limit)}"
    
    checks.append({
        "rule_id": "FIN-001",
        "name": "Meal limit",
        "checked": fin001_checked,
        "passed": fin001_passed
    })
    
    # FIN-003: Deadline check
    max_age_days = rules["max_age_days"]
    age_days = (today - expense_date).days
    fin003_passed = age_days <= max_age_days
    
    checks.append({
        "rule_id": "FIN-003",
        "name": "Expense age",
        "checked": f"{age_days} days old, limit is {max_age_days} days",
        "passed": fin003_passed
    })
    
    # FIN-008: Duplicate check
    current_vendor_norm = _normalize_vendor(claim["vendor"])
    current_pair = (current_vendor_norm, expense_date)
    fin008_passed = current_pair not in earlier_set
    
    checks.append({
        "rule_id": "FIN-008",
        "name": "Duplicate",
        "checked": f"vendor '{claim['vendor']}' on {claim['expense_date']}: {'not found' if fin008_passed else 'found'} in earlier claims",
        "passed": fin008_passed
    })
    
    # Determine decision based on the three checks
    if not fin008_passed:
        return {"decision": "refused", "decided_by": "FIN-008", "checks": checks}
    
    if not fin003_passed:
        return {"decision": "refused", "decided_by": "FIN-003", "checks": checks}
    
    if not fin001_passed:
        return {"decision": "manager_review", "decided_by": "", "checks": checks}
    
    # All three checks passed
    return {"decision": "approved", "decided_by": "AUTO-001", "checks": checks}
