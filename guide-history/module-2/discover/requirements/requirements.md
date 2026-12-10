# Requirements - Module 2: RAG over the Handbook

## Goal
Enable FinnacleDesk to answer Finance questions using the company handbook instead of Gemini's general knowledge. The desk must find relevant handbook rules, give them to Gemini as context, and cite only the rules that the search actually found—never showing made-up rule IDs like FIN-099.

## Functional Requirements

### FR1: Split handbook into searchable rules
**What:** Parse the Finance handbook markdown into 12 separate rule passages, one per rule.

**Detail:** Each rule starts with a heading matching `### **RULE_ID Title**` (e.g., `### **FIN-001 Meals**`). Extract:
- `rule_id`: the identifier (e.g., "FIN-001")
- `title`: the heading text (e.g., "Meals")
- `text`: the paragraph content from after the heading to the next heading (or end of file), with leading/trailing whitespace stripped
- `full_content`: formatted as `"{rule_id} {title}\n\n{text}"` for embedding

**Why:** Embeddings work best on focused passages. One rule per passage means the search can find the most relevant rules, not just the most relevant paragraphs within a large document.

**Test:** `test_the_handbook_splits_into_its_12_rules()` checks that 12 rules are extracted, and `test_each_rule_has_its_id_title_and_text()` verifies FIN-001 has correct title, includes "2,500" in text, and doesn't include FIN-003.

---

### FR2: Find closest rules by semantic similarity
**What:** Given a question, return the TOP_K (5) most relevant handbook passages, ranked by semantic similarity.

**Detail:** 
1. Embed the question using `embed_question()` (Gemini with RETRIEVAL_QUERY task type)
2. Query the ChromaDB collection with cosine distance metric
3. Convert each result's distance to a score: `max(0.0, min(1.0, 1 - distance))`
4. Return passages best-first, each containing: `rule_id`, `title`, `text`, `source` (from metadata), and `score` (0 to 1)

**Why:** Cosine similarity finds rules that mean the same thing as the question, even when the words differ. The 0-1 score tells handler.py how confident to be: 0.7+ is "verified", below that is "partial".

**Test:** `test_the_closest_rule_comes_first()` uses a fake embedder pointing at FIN-003, which should come first with score > 0.99. `test_passages_are_best_first_with_all_their_fields()` checks descending scores, 0-1 bounds, and required fields.

---

### FR3: Extract only real rule citations
**What:** Given Gemini's reply and the passages the search found, return the rule IDs that (a) the reply mentions and (b) the search actually found, in the order the reply first mentions them.

**Detail:**
1. Find all strings matching `\b[A-Z]+-\d{3}\b` in the reply (e.g., "FIN-001", "AUTO-001")
2. Keep only IDs that appear in the passages list (check `passage["rule_id"]`)
3. Preserve the order from the reply, deduplicated (first mention only)
4. No AI call—pure Python string matching

**Why:** Gemini sometimes invents plausible-sounding rule IDs (hallucination). Filtering ensures the finance team can trust every citation to be a real rule the search found. This is a critical guardrail for a system where accuracy matters.

**Test:** `test_only_rule_ids_the_search_found_are_kept()` checks that FIN-099 is filtered out even though the reply mentions it. `test_a_made_up_rule_is_never_shown_as_a_source()` runs end-to-end through handler.py.

## Guardrails

### G1: Never cite a rule the search didn't find
**Risk:** If a made-up rule ID appears as a source, the finance team can't verify the answer, breaking trust.

**Enforcement:** `found_rule_ids()` returns only IDs present in the passages list. handler.py uses this filtered list to build citations, so a hallucinated ID never reaches the UI.

**Test:** `test_a_made_up_rule_is_never_shown_as_a_source()` confirms FIN-099 isn't cited even when Gemini mentions it.

---

### G2: Scores stay between 0 and 1
**Risk:** Invalid scores break the confidence logic in handler.py (0.7+ threshold for "verified").

**Enforcement:** `search()` clamps the score with `max(0.0, min(1.0, 1 - distance))`, handling any floating-point edge cases.

**Test:** `test_passages_are_best_first_with_all_their_fields()` asserts `0.0 <= score <= 1.0` for every passage.

---

### G3: Rules don't overlap
**Risk:** If a rule's text includes the next rule's heading and content, embeddings become confused (mixing two topics in one vector).

**Enforcement:** `split_into_rules()` ends each rule's text at the next heading that matches `### `, so rule boundaries are clean.

**Test:** `test_each_rule_has_its_id_title_and_text()` checks that FIN-001's text doesn't contain "FIN-003".

## Testing Strategy

| Requirement | Test Method |
|-------------|-------------|
| FR1: Split handbook | Unit tests with saved handbook, checking count, structure, and boundaries |
| FR2: Semantic search | Fake embedder points at FIN-003; verify it ranks first with high score |
| FR3: Filter citations | Mock reply with real and fake IDs; verify only real IDs pass through |
| G1: No hallucinations | End-to-end test with mocked Gemini reply mentioning FIN-099 |
| G2: Score bounds | Assert on every passage in search results |
| G3: No overlap | Check FIN-001 text doesn't contain next rule's ID |

All tests use the saved handbook (`handbook/finance-policy.md`), a fake embedder, and a throwaway ChromaDB collection, so no API key is needed except for the live test (which is skipped by default).

## Out of Scope
- Changing the given helpers (`embed_question`, `open_collection`, `call_gemini`)
- Modifying the UI or main.py
- Adding conversation history to search
- Reranking or filtering passages by score threshold
- Highlighting the cited text within passages
