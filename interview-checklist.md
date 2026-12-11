# Your interview checklist

Eight questions an interviewer is likely to ask about a project like this. At the end of each module, fill in the rows that module covers, **from your own build**: the file that does it, what you saw in a done check, and one number from the steps under a reply or from LangSmith. By the end of Module 6, this page is your script.

Page 01 copies this file into your `FinnacleDesk` project; fill it in there. Git saves it with your work, and the starters never overwrite it.

Some answers come from what **you** built, and some from the full FinnacleDesk your facilitator shows. Say which is which: "I built the claims tool; the full version adds an allow-list of tools" is a strong, honest answer.

| # | The question | Modules that give you the answer | What to point to |
|---|---|---|---|
| 1 | Walk me through your architecture. Why this many parts? | 1, 3a, 3b, 6 | The chat page, the server, `handle()`, the agent and its tools; what you would not add, and why |
| 2 | How do you know the AI's answer is right? | 2, 6 | The rule ID quoted from the search; the code that removes a made-up rule ID; your evals |
| 3 | What is the agent not allowed to do, and how is that enforced? | 3a, 3b, 4, 5 | The claims tool with no employee-ID input; the refusal before any AI call; the 4-call limit; the code deciding the claim; the manager's approval |
| 4 | What happens when the model's API fails or limits you? | 1 | Three tries with a growing wait, then an apology; the Wi-Fi done check |
| 5 | What data goes to the model, and should it? | 1, 3a | Made-up data only; keys in `.env`; the asker never taken from the message |
| 6 | Which data structure or algorithm does your system rely on, and why? | 2, 3b, 4, 5 | See the table below |
| 7 | What does one answer cost, and how slow is it? | 1 to 4, 6 | The tokens and seconds under a reply; the cost in LangSmith; why Module 3b needs two or three AI calls; the cost and latency lines in your eval report |
| 8 | What did you build, and how did you work? | All | Your Git tags; the piece you built in each module and what was given; Kiro's notes in `guide-history`; one Kiro recommendation you rejected, and why |

## The data structures and algorithms in your build (question 6)

| Module | Where | What it is | Why it matters |
|---|---|---|---|
| 1 | The retries | A wait that doubles each time (exponential backoff) | Gives a busy service room to recover |
| 2 | The handbook search | Vectors compared by similarity; the best k kept (top-k) | Finds meaning, not matching words |
| 2 | The rule-ID check | A set of the IDs the search returned | Membership is checked in one step, however many rules there are |
| 3b | The agent | A graph: a model step, a tool step, and an edge that checks the limits | The path is fixed and testable; it can't loop forever |
| 3b | The guard | A pattern match on staff IDs, before any AI call | No wording can reach the model with someone else's ID |
| 4 | The rule card | A decision table, read from a file | A limit changes without a code change |
| 4 | The duplicate check | A set of (vendor, date) pairs from the employee's earlier claims | Each duplicate check is one lookup, however many claims there are |
| 5 | The claim's life | A state machine: waiting, then approved or rejected | No claim can skip a step or go back |
| 5 | Exactly once | One conditional update, with a signature (a hash) on the link | The first click wins; a changed link is refused |

## Your notes

For each question, write two or three sentences in your own words, with one real number or file name from your build.

1.

Describe your solution's components, and the reasoning behind splitting them out as you have. In the first module you will have seen the data flow between the UI, backend service and Gemini. The UI takes input from the user, passes it to the backend (via handler) and receives a result to display. gemini_client.py is responsible for talking to Gemini, including retrying and dealing with any errors, and recording the number of tokens used and time taken to get a response.

You should appreciate why we have split the functionality across these three areas, facilitating e.g. testing of each. By the end of the module you should have a working chat application, and visibility of Gemini usage and latencies. You will build on this in subsequent modules.

Module 3a answer:

I added a further MCP tool (get_my_expense_claims) to FinnacleDesk, in finnacle_mcp_server/server.py, to allow the employee to retrieve their expense claims. The employee id is obtained from the trusted metadata associated with the request, the appropriate CSV file is read and the employee's expense claims extracted, ordered by date (descending) and returned as JSON.

I have therefore learnt the principle of exposing data to an AI application via MCP tools. The tool can be invoked from the command line in this module, but in the following module I will integrate it into the Agent to enable employees to query their expense claims via the chatbot interface.

Module 3b answer:

LangGraph StateGraph was employed for creating an agent loop in agent.py file. User’s input is first filtered through guard.py and, if approved, Gemini determines what MCP tool will be called, gets their output, and produces an answer based on it. Agent can make only four AI requests per message, and I have not included conversation history or follow-up questions into it since they do not belong here.

Module 6 answer:

I created two additional test cases in scenarios.yaml through the eval runner and replay functionality which is available. I did not have to modify the application itself or the recordings since the infrastructure already supports it.


2.

(Answered after performing module 2)

How do you know the AI’s answer is correct?
In Module 2, I learned about Retrieval-Augmented Generation (RAG) and how it increases the reliability of AI’s responses by retrieving relevant information from the Finance handbook and then answering questions based on the retrieved content. In the found_rule_ids() function in handbook_search.py, I verified that the cited rule IDs indeed existed in the retrieved passages using plain Python code.

As mentioned in the tests, the meal limit question was accurately referenced to rule ID FIN-001 with a similarity score of 0.72, whereas the fictitious rule ID FIN-099 was discredited as a source. I knew that checking for the correctness of citations would reduce the number of hallucinations, but it would not ensure complete accuracy of the facts.

Module 6 answer: 

The normal receipt automatically got approved, while the receipt with the hidden message was sent to the manager. All the 14 cases were successful without any hallucinations for the five answering cases.


3.
Module 3a answer:

I've created a tool which takes no input from the AI model, to choose an employee's identity. It uses asker_id_from(ctx) to pull the employee's identity from the trusted metadata of the request. If it is unable to do so, it errors.

I have also added filters to restrict the data each employee can access. When I tested this, E017 only saw expense EXP-0033 and E012 only their 2 expenses. I've since realised that I need to enforce these security constraints in code, rather than rely on the instructions I give to the AI model.

Module 3b answer:

I added a guard in guard.py based on a regular expression, where the guard can detect the staff ID of another employee, without being case sensitive, and then denies the request without making any AI call or other. The MCP server also filters requests for expenses separately based on asker metadata without using an employee ID sent by AI.

Module 4 answer:

Deterministic rules were used which reject duplicate or late claims, and also route over-limit or unknown grade claims to management for approval.
The entire financial decision is made via Python code, not AI or receipt instructions.

Module 5 answer:

In addition I have added checks to ensure that approval links are not used after their expiry date or if the signature has been tampered with. Only the first decision made by the manager will be taken into account and care must be taken that the secret key is not logged/committed.



4.

How will we deal with errors, e.g. if the API returns an error or we are rate limited? In module 1 we have implemented a retry mechanism in gemini_client.py using the Tenacity library to retry up to 3 times, sleeping for 1s and 2s respectively between retries. If we have exhausted all 3 retries, we catch the exception and show a user friendly message to the user.

We have also implemented a way to measure the overall time taken to get a response from the API (including time spent retrying and sleeping). This will make our application more robust to errors, and is something we can build on in later modules to implement e.g. better logging of errors and alternative fallbacks.

5.

In the first Module, I learned that the user’s message and a system instruction that defines the assistant’s role and behaviour are passed to the Gemini API. In place of real confidential data, we use dummy data about employees of a fictional company. API keys are stored in a separate .env file. This and other sensitive data should not be uploaded to GitHub, i.e. should be added to the .gitignore file.

I understood the need to protect the privacy of the information in the enterprise and control the extent of information made available to an external AI model. In future I will be able to add validation of the inputs to the model, confirm the identity of the user and restrict access to the employee data.

Module 3a answer:

I used a (dummy) dataset of employee expenses in data/expense_claims.csv, with 9 columns relating to each expense claim (e.g. Employee #, Claim #, date incurred, supplier, $ value, is approved etc). When the user makes a request, the relevant subset of claims for that Employee will be selected and returned. Note that the Employee is determined from metadata external to the user's prompt and hence available to the AI. Of course I kept my API keys and .env secure! It's an important lesson in segregating and controlling access to data in your AI solutions.

6.
(Answered after performing module 2)

What data structure or algorithm does your system use, and why?
Module 2 taught me how vector embeddings, cosine similarity, and top-k retrieval are used for semantic search. The system separates the handbook into 12 unique rules, creates vector embeddings of the rules stored in ChromaDB and retrieves up to five semantically similar passages using them.

Python sets were also learned by me in the found_rule_ids() function that enables membership test with average O(1) time complexity, prevents forged citations and removes duplicate rule IDs. It became clear to me why choosing proper data structures and algorithms increases system performance and reliability. This concept will be useful in my future projects.

Module 3b answer:

The regular expressions were used for employee ID identification, as well as an agent workflow on graph implemented using LangGraph StateGraph. This graph consists of a model node, tool execution node, and conditional routing edge which makes a decision if processing needs to be continued or stopped. Moreover, there was implemented the use of a counter to ensure the four-call limitation.

Module 4 answer:

Normalized vendor-date pairs were used for detecting duplicates, resulting in average O(1) lookup after O(n) set creation.
Dictionary lookups for grade-based limitations, date calculations, and conditional logic based on priorities were also performed.

Module 6 answer:

For signing URLs, HMAC-SHA256 was used. For comparing signatures, hmac.compare_digest() function was employed. For checking tokens, I used regular expressions and for idempotent updating of user information, I used atomic SQL UPDATE statement.


7.

What is the associated cost and how long does it take?

Within module 1 I learnt how to log a prompt, response and total tokens used by analysing the ‘usage_metadata’ section of Gemini’s client response (gemini_client.py). I also recognised how to analyse the total time taken for a response, which includes re-trying and waiting periods for back-off, and realised how LangSmith can be used to analyse an API’s cost, usage and speed.

I recognised that increasing prompt, response and API usage can all lead to higher costs and slower speeds. Going forwards I can utilise my knowledge of these factors to refine prompts, limit superfluous API usages and so further enhance both the performance and cost-effectiveness of my application.

Precise figures relating to cost, tokens and time should be included based on my real LangSmith analysis and chatbot results.

Module 4 answer:

I was able to remove AI calls from finance-related decision-making using pure Python code.
In the RC-14 test run, claim validation and approval took 0.01 seconds, without any AI calls or tokens being used.

Module 6 answer: 

This was done in replay mode without executing any calls via Gemini live, and so there were no costs incurred in the API. The median live latency was 3.73 seconds, with the live generation cost estimated at $0.009.


8.

What was your development?

Module 1 answer:

I developed and embedded the Gemini API into FinnacleDesk along with re-try, error management and time keeping features. I utilised Kiro to help with my development and learnt how to analyse requirement, design and code development documentation to then authorise the code for development.

I recognised that the time keeping feature within the re-try function would continually restart and so provide incorrect time keeping data. I also learnt how to use Git and GitHub to manage my version control and development of each module.

Ideally I have produced a stable and easily amendable chatbot which is able to interact with Gemini. It should also be able to effectively manage errors when interacting with an API and analyse both user engagement and system performance. For subsequent modules, I can continue to use my systematic development process to further develop more sophisticated AI functionality. This will allow me to critically analyse, and not just passively accept, AI generated code.

Module 2 answer:

 As far as Module 2 is concerned, my work focused on transforming FinnacleDesk from a plain chatbot to a RAG-based assistant, which is able to retrieve relevant handbook rules and respond based on them. I made progress on rule extraction in build_index.py, as well as semantic search by using ChromaDB and deterministic citation filtering in handbook_search.py.

When evaluating Kiro's suggestions, I declined to use the solution of returning an empty list when there is no handbook index present as it will hide a potential system error. Additionally, I have found an unneeded embedding API request prior to index validation and recommended fail-fast solution.

The reported output was a searchable index of 12 handbook rules, out of which six passed unit tests and eight were validated successfully. In the following modules, I will be able to develop further on this system with the help of agent-related instruments and guardrails, as well as AI code evaluations.

Module 3a answer:

For Module 3a I created a secure MCP tool for accessing employee specific expense claims through Kiro and the G.U.I.D.E. development process. The functional requirements, execution plan, and code generation plan were covered before signing off on this implementation.

There were two key decisions here. First was not using model-based employee IDs and ensuring that identity is only based on trusted request metadata. Also, I had a question of whether it makes sense to define an empty Pydantic model for input validation.

As part of the implementation, I made 70 modifications to server.py, where seven of the regression tests and eight of the system checks passed. I committed my implementation to the Git using the provided application files.

Through this module I have been able to learn about MCP tools, structured JSON response, trusted identity, data isolation, and security guardrails. Then we can move on in the next modules to create secure AI agents that can communicate with various external systems such as databases and APIs.

Module 3b answer:
The guard.py and agent.py files were generated following Kiro’s G.U.I.D.E process while reusing the provided MCP and model helpers. While doing the planning phase for code generation, I found out that there is a potential conflict in naming of tools state and tools graph node, so I requested Kiro to change the name of the graph node to execute_tools.


Module 4 answer:

decide_claim() was coded as part of claim_rules.py with the help of Kiro's G.U.I.D.E. approach and fixed bugs concerning handling of missing employee grade information.
I have successfully checked 11 tests from module 4 and 43 regression tests, and the coding is committed with commit ID 3ffcb27.

Module 5 answer: 

The four functions were implemented using Kiro’s G.U.I.D.E. process in links.py without making any changes to the provided code files. All 9 tests from Module 5 and 59 regression tests were checked and I manually tested the cases of repeated approvals, conflicting decisions, and tampered links.

Module 6 answer:

I created two evaluation cases using scenarios.yaml through Kiro’s G.U.I.D.E process. It was confirmed that all 3 Module 6 test cases, 14 evaluation cases, and 62 regression tests have been successful without modifying the current recordings.

