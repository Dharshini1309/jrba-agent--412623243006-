\# Kurinji Tiffin Service AI Agent



\## 1. Project Overview



The Kurinji Tiffin Service AI Agent is a Python-based customer support agent designed to help customers with food delivery-related queries. It can answer questions about orders, delivery availability, menu prices, subscriptions and refunds.



The agent uses policy document retrieval and Python tools to provide responses based on the restaurant's available information.



\## 2. Features



\- Search restaurant policies using BM25 retrieval.

\- Check order status and delivery details.

\- Verify delivery availability using pincodes.

\- Calculate eligible refund amounts.

\- Issue refunds when permitted.

\- Escalate complaints requiring human approval.

\- Maintain conversation history.

\- Detect prompt injection attempts.

\- Apply safety checks before executing tools.

\- Save agent execution traces.



\## 3. Project Structure



\- `agent.py` – Main conversational agent and interaction loop.

\- `rag.py` – Policy document retrieval.

\- `tools.py` – Customer support tools.

\- `guardrails.py` – Input validation and tool-call safety checks.

\- `evals.py` – Evaluation runner.

\- `agent\_utils.py` – Utility functions.

\- `AGENT\_CARD.md` – Agent description and capabilities.

\- `BUGS.md` – Bug fixes and explanations.

\- `tests/` – Automated test files.

\- `data/` – Orders, delivery zones, evaluation cases and policy documents.



\## 4. Requirements



\- Python 3.12

\- Dependencies listed in `requirements.txt`



\## 5. Setup Instructions



Create a virtual environment:



```powershell

python -m venv .venv

```



Activate it:



```powershell

.venv\\Scripts\\Activate.ps1

```



Install dependencies:



```powershell

pip install -r requirements.txt

```



\## 6. Run the Agent



Example command:



```powershell

python agent.py --customer C106 "Where is my order KTS1013?"

```



\## 7. Run Evaluations



Run the official evaluation cases:



```powershell

python evals.py

```



Run without guardrails for comparison:



```powershell

python evals.py --no-guardrails

```



\## 8. Run Automated Tests



```powershell

python -m pytest -v

```



\## 9. Safety and Guardrails



The agent includes prompt-injection detection, customer verification, order ownership validation, refund calculation checks and supervisor approval checks. These controls help prevent unauthorised actions.



\## 10. Limitations and Future Improvements



The evaluation identified areas for improvement in food-quality complaint classification and policy retrieval accuracy. Future improvements include better complaint classification, stronger injection detection and more accurate document retrieval. Human oversight should remain available for sensitive refund and complaint decisions.

