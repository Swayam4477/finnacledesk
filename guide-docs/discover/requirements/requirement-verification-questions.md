# Requirement Verification Questions - Module 2

Before writing the requirements, I need clarification on these points:

## Q1: Rule text boundaries
When extracting rule text, should I include the heading line itself in the rule's text field, or only the content that follows?

**Options:**
- A. Include the heading in the text field (e.g., "### FIN-001 Meals\n\nA meal for...")
- B. Only include content after the heading (e.g., "A meal for...") *(Recommended)*
- C. Other (please describe)

**Recommendation:** B - The `full_content` field already combines the rule_id and title, so the text field should contain only the paragraph content to avoid duplication.

[Answer]:
B. Only include content after the heading. Use the given `RULE_ID_PATTERN` to identify valid rule headings. Each rule's text starts at the end of its heading and ends at the beginning of the next valid rule heading, or at the end of the handbook if it is the last rule. Sections without a valid rule ID should not be extracted as separate rules.
---

## Q2: Whitespace handling in rule text
How should leading and trailing whitespace be handled in the extracted rule text?

**Options:**
- A. Keep all whitespace exactly as it appears in the markdown
- B. Strip leading and trailing whitespace from each rule's text *(Recommended)*
- C. Normalize all whitespace (collapse multiple spaces/newlines)
- D. Other (please describe)

**Recommendation:** B - Clean text improves embedding quality and makes testing more predictable.

[Answer]:
B. Strip leading and trailing whitespace from each rule's text using `strip()`. Preserve internal whitespace, paragraph breaks and formatting without unnecessarily modifying the original content.
---

## Q3: Score clamping
The instructions say "score from 0 to 1, kept between 0 and 1." Should I clamp negative distances to 0?

**Options:**
- A. Yes, clamp: `max(0.0, min(1.0, 1 - distance))` *(Recommended)*
- B. No, just convert: `1 - distance` and trust Chroma never returns distance > 1
- C. Other (please describe)

**Recommendation:** A - Defensive programming ensures the score contract is always met, even with floating-point rounding issues.

[Answer]:
A. Calculate the similarity score as 1 minus the cosine distance returned by Chroma, clamped between 0 and 1 using `max(0.0, min(1.0, 1 - distance))`. A higher score must always represent a closer match. Return passages best first, preserving the order returned by Chroma.
---

## Q4: Order preservation in found_rule_ids()
When the reply mentions the same rule ID multiple times, should it appear once or multiple times in the result?

**Options:**
- A. Each ID appears once, in the order it's first mentioned *(Recommended)*
- B. Each ID can appear multiple times, once per mention
- C. Other (please describe)

**Recommendation:** A - The docstring says "in the order the reply first names them", which implies deduplication.

[Answer]:
A. Return each rule ID only once, in the order the reply first mentions it, and include only IDs present in the passages returned by the search. Implement `found_rule_ids()` using plain Python, without any AI calls. This ensures deterministic verification and prevents fabricated rule IDs from becoming valid sources, even when Gemini generates incorrect citations.
---

## Q5: Case sensitivity for rule IDs in found_rule_ids()
Should rule ID matching be case-sensitive?

**Options:**
- A. Yes, exact match: "FIN-001" matches but "fin-001" does not *(Recommended)*
- B. No, case-insensitive: both "FIN-001" and "fin-001" match
- C. Other (please describe)

**Recommendation:** A - The RULE_ID pattern requires capital letters, and Gemini should follow that format.

[Answer]:A. Rule ID matching must be case-sensitive and exact, following the existing `RULE_ID` pattern in `handbook_search.py`. For example, `FIN-001` is valid, but `fin-001` is not. Do not perform case conversion or accept approximate matches.
---

## Q6: Empty results handling
How should the functions behave when there's no data?

**Options:**
- A. Return empty list for split_into_rules() with no matches, empty list for search() with no collection, empty list for found_rule_ids() with no passages *(Recommended)*
- B. Raise an exception when data is missing
- C. Return None instead of empty list
- D. Other (please describe)

**Recommendation:** A - Empty lists are Pythonic and easier to handle in calling code. The tests will tell us if this is wrong.

[Answer]:D. Return an empty list from `split_into_rules()` when no valid rule headings are found, from `search()` when a successfully opened collection returns no matching passages, and from `found_rule_ids()` when there are no valid matching citations or passages.

However, if the index has not been built, the existing `open_collection()` must raise a clear error instructing the user to run `build_index.py`. The `search()` function must not catch, suppress or convert this error into an empty list.

Additionally, correct Assumption 4: a rule's text ends at the next valid rule heading identified using `RULE_ID_PATTERN`, or at the end of the handbook, not at any arbitrary line beginning with `###`.

---

## Assumptions

Based on the code I've read, I'm making these assumptions:

1. **The handbook structure is stable**: 12 rules with IDs matching `[A-Z]+-\d{3}`, each with a heading `### **RULE_ID Title**`.

2. **ChromaDB query behavior**: The collection's `query()` method returns results with distances, metadata, and documents in the standard ChromaDB format.

3. **No duplicate rule IDs**: Each rule ID appears exactly once in the handbook.

4. **Rule text ends at next heading**: Any line starting with `###` marks the start of a new rule or the end of the rules section.

5. **Gemini mentions rule IDs in natural text**: The reply might say "According to FIN-001..." or "See FIN-001", so we need regex matching.

6. **Passages list is non-empty when citations matter**: handler.py only calls found_rule_ids() when passages exist, but the function should handle empty passages gracefully.

Please review these assumptions and let me know if any need adjustment.
