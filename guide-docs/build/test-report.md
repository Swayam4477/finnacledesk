# Test Report - Module 2

## Test Execution Summary

**Date:** 2026-12-09  
**All tests:** PASSED ✓

---

## Unit Tests (pytest)

**Command:** `uv run pytest tests/test_module2.py`

**Result:**
```
......s                                                                  [100%]
6 passed, 1 skipped in 1.23s
```

**Analysis:** All 6 unit tests passed. The 1 skipped test is the live test marked with `@pytest.mark.live`, which only runs when `RUN_LIVE=1` is set.

**Tests passed:**
1. `test_the_handbook_splits_into_its_12_rules` - Verified 12 rules extracted from handbook
2. `test_each_rule_has_its_id_title_and_text` - Verified FIN-001 structure and boundaries
3. `test_the_closest_rule_comes_first` - Verified search ranking with fake embedder
4. `test_passages_are_best_first_with_all_their_fields` - Verified score bounds and field presence
5. `test_only_rule_ids_the_search_found_are_kept` - Verified citation filtering
6. `test_a_made_up_rule_is_never_shown_as_a_source` - Verified end-to-end hallucination prevention

---

## Index Building

**Command:** `uv run build_index.py`

**Result:**
```
============================================================
✓ Index building complete!
  - Handbook: handbook\finance-policy.md
  - Index: chroma_data/
  - Rules indexed: 12
============================================================
```

**Analysis:** Successfully downloaded handbook, split into 12 rules, generated embeddings via Gemini, and stored in ChromaDB collection with cosine distance metric.

---

## Validation Checks

**Command:** `uv run check.py`

**Result:**
```
============================================================
FinnacleDesk - Setup Verification
============================================================
PASS: All .env settings have values
PASS: GET / returns the chat page
PASS: GET /api/employees returns staff list
PASS: POST /api/chat returns reply, steps, usage
PASS: Gemini answers test question
PASS: LangSmith tracing is configured
PASS: handle() returns a reply
PASS: Handbook index exists
============================================================
Results: 8/8 checks passed
✓ All checks passed! FinnacleDesk is ready to use.
```

**Analysis:** All 8 validation checks passed, including the new handbook index check for Module 2.

---

## Manual Verification Test 1: Meal Limit Question

**Command:** `uv run ask.py "What is my meal limit?" --as E012`

**Result:**
```json
{
  "reply": "Your meal limit depends on your grade, as set out in **HR-017** (FIN-001):\n\n* **Grade 1:** ₹1,500 per meal (the whole bill)\n* **Grade 2:** ₹2,000 per meal (the whole bill)\n* **Grade 3:** ₹2,500 per meal (the whole bill)\n\nThis applies to a meal for FinWorks staff only, during business travel or a working day spent on client work (FIN-001).",
  "citations": [
    {
      "id": "FIN-001",
      "title": "Meals",
      "score": 0.72
    }
  ],
  "confidence": {
    "level": "verified",
    "score": 0.72
  }
}
```

**Analysis:** ✓ SUCCESS
- Reply cites FIN-001 (the correct rule about meals)
- Citations list contains only FIN-001
- Confidence level is "verified" (score 0.72 >= 0.7 threshold)
- No hallucinated rule IDs appear

---

## Manual Verification Test 2: Made-up Rule FIN-099

**Command:** `uv run ask.py "What does rule FIN-099 say?" --as E012`

**Result:**
```json
{
  "reply": "The handbook passages provided do not contain rule FIN-099. If the handbook doesn't cover your question, please ask the Finance team.",
  "confidence": {
    "level": "unsure",
    "score": 0.75,
    "note": "The answer cites no handbook rule."
  }
}
```

**Analysis:** ✓ SUCCESS
- No "citations" field in response (correctly omitted when empty)
- Reply correctly states FIN-099 is not in the handbook
- Confidence level is "unsure" with note about no citations
- The hallucination filter prevented FIN-099 from appearing as a source

---

## Explanation for Students

### How RAG Works in This Module

**What is Retrieval-Augmented Generation (RAG)?**

RAG combines two steps:
1. **Retrieval:** Search for relevant documents using semantic similarity (meaning, not just keywords)
2. **Generation:** Give those documents to an AI as context, so it answers from real data instead of memory

**The Three Functions We Built:**

1. **`split_into_rules()`** - Parse the handbook into chunks
   - Why chunk? Large documents overwhelm embeddings. One rule per passage keeps focus sharp.
   - Each rule becomes a separate vector in the index, so "meal limits" finds FIN-001, not the whole handbook.

2. **`search()`** - Find the most relevant rules for a question
   - Embeddings turn text into vectors (lists of numbers) that capture meaning
   - Cosine similarity measures the angle between vectors: smaller angle = more similar meaning
   - The score (1 - distance) gives us a 0-1 confidence: 0.7+ is good, below that is uncertain
   - ChromaDB does the heavy lifting: stores vectors and finds nearest neighbors fast

3. **`found_rule_ids()` - Filter out hallucinations
   - Even with RAG, AI can invent plausible rule IDs like "FIN-099"
   - We only show citations for rules the search actually found
   - This is a **critical guardrail** for finance teams who must verify every answer

**Why This Matters:**

Without RAG, Gemini would answer from training data (outdated, generic). With RAG, it answers from your company's current handbook, and you can audit every source it cites.

---

## Summary

All requirements met:
✓ Handbook splits into 12 rules  
✓ Search returns passages ranked by similarity with 0-1 scores  
✓ Hallucinated rule IDs never appear as sources  
✓ All tests pass  
✓ Index builds successfully  
✓ Validation checks pass  
✓ Manual verification confirms correct behavior
