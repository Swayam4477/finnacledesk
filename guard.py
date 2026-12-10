"""Module 3b: the guard. It runs before the agent, so a refused message never reaches the AI model."""

import re


def refusal_for(text: str, asker_id: str) -> dict | None:
    """Refuse a message that names another employee's staff ID.

    Staff IDs look like E012; people may type them in lower case too (e012).
    Return None if the message may go on: it names no staff ID, or only the asker's own.
    Otherwise return {"title": "...", "reason": "..."}, in plain words for the employee.
    """
    # Find all staff IDs (E followed by 3 or 4 digits, case-insensitive, whole words)
    found_ids = re.findall(r"\bE\d{3,4}\b", text, re.IGNORECASE)
    
    if not found_ids:
        return None
    
    # Normalize to uppercase for comparison
    asker_id_upper = asker_id.upper()
    found_ids_upper = [fid.upper() for fid in found_ids]
    
    # Check if any found ID differs from asker's ID
    for found_id in found_ids_upper:
        if found_id != asker_id_upper:
            # Refuse with exact approved wording
            return {
                "title": "Only your own claims",
                "reason": "You can only see your own expense claims. Other employees' claims are private."
            }
    
    # All found IDs match the asker's own ID, or no IDs found
    return None

