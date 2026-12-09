# Execution Plan - Module 2

## Files to Change

### 1. `build_index.py` - Implement `split_into_rules()`
**Location:** Line 44 (replace `raise NotImplementedError`)

**What:** Parse cleaned markdown text into a list of rule dictionaries.

**How:**
1. Use `re.finditer()` with the given `RULE_ID_PATTERN` to find all rule headings
2. For each match, extract rule_id (group 1) and title (group 2)
3. Find the text from the end of the heading to the start of the next heading (or end of string)
4. Strip whitespace from the text
5. Build `full_content` as `f"{rule_id} {title}\n\n{text}"`
6. Return list of dicts with keys: `rule_id`, `title`, `text`, `full_content`

**Why first:** The index builder needs this before we can test search functionality.

---

### 2. `handbook_search.py` - Implement `search()`
**Location:** Line 56 (replace `raise NotImplementedError`)

**What:** Query ChromaDB for the TOP_K most similar passages and convert to our passage format.

**How:**
1. Call `embed_question(question)` to get the query vector
2. Call `open_collection()` to get the ChromaDB collection
3. Query the collection: `collection.query(query_embeddings=[vector], n_results=TOP_K)`
4. Extract results from ChromaDB's response structure (distances, metadatas)
5. For each result, build a passage dict with metadata fields plus score = `max(0.0, min(1.0, 1 - distance))`
6. Return the list (already best-first from ChromaDB)

**Why second:** Depends on the index existing, which requires `split_into_rules()` to work.

---

### 3. `handbook_search.py` - Implement `found_rule_ids()`
**Location:** Line 66 (replace `raise NotImplementedError`)

**What:** Extract rule IDs from the reply that actually exist in the search results.

**How:**
1. Build a set of valid rule IDs from passages: `{p["rule_id"] for p in passages}`
2. Use `re.findall()` with the `RULE_ID` pattern to find all IDs in the reply
3. Filter to keep only IDs in the valid set, preserving order
4. Deduplicate by tracking seen IDs (keep first occurrence only)
5. Return the filtered list

**Why third:** This is pure Python processing of search results, independent of indexing or ChromaDB.

## Tests to Run

### During development (after each function)
1. After `split_into_rules()`: `uv run pytest tests/test_module2.py::test_the_handbook_splits_into_its_12_rules -v`
2. After `split_into_rules()`: `uv run pytest tests/test_module2.py::test_each_rule_has_its_id_title_and_text -v`
3. After `search()`: `uv run pytest tests/test_module2.py::test_the_closest_rule_comes_first -v`
4. After `search()`: `uv run pytest tests/test_module2.py::test_passages_are_best_first_with_all_their_fields -v`
5. After `found_rule_ids()`: `uv run pytest tests/test_module2.py::test_only_rule_ids_the_search_found_are_kept -v`

### Full test suite
6. `uv run pytest tests/test_module2.py` - All tests including end-to-end handler test
7. `uv run build_index.py` - Verify index builds with 12 rules
8. `uv run check.py` - Linting and format checks

### Manual verification (success criteria)
9. `uv run ask.py "What is my meal limit?" --as E012` - Should cite FIN-001
10. `uv run ask.py "What does rule FIN-099 say?" --as E012` - Should show no citation for FIN-099

## What We Will NOT Do

- Change any given functions (`embed_question`, `open_collection`, `embed_passages`, `build_index`, `clean_markdown`, `download_handbook`)
- Modify `handler.py`, `main.py`, or the UI
- Change `tests/test_module2.py` (it's locked)
- Add conversation history to search
- Implement a score threshold filter
- Modify the ChromaDB version (stays at 1.5.9)
- Change the TOP_K constant (stays at 5)
- Add any dependencies to pyproject.toml

## Work Breakdown

This is one unit of work with three functions that build on each other:
1. Parse the handbook → enables indexing
2. Search the index → enables retrieval
3. Filter citations → enables safe display

Total estimated implementation: ~50 lines of Python across three functions.
