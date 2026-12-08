# FinTrack — Smart Personal Finance and Expense Management
SZABIST University Larkana · Hackathon Fall 2026 · Zubair Karim (2412198)

## Run on Windows (PowerShell or CMD)
1. Extract the ZIP and open a terminal inside the FinTrack directory.
2. Install Python 3.11 or 3.12 (enable Add Python to PATH).
3. Run:
   ```powershell
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   .venv\Scripts\python -m streamlit run app.py
   ```
Open http://localhost:8501 if it doesn't open automatically. The SQLite database and fictional dataset are generated on first launch. No real financial data or external services are needed.

Linux/macOS: use `python3 -m venv .venv`, then `.venv/bin/python` instead of `.venv\Scripts\python`.

## Professional interface
The dashboard uses an accessible light theme, custom styling, interactive Plotly charts, date presets, search and type filtering, budget progress cards and delete confirmation.

## Demo accounts
- demo_alice / DemoOnly123!
- demo_bilal / DemoOnly123!

Each has three months of fictional income, expenses and budgets, with food overspending and transport within budget. Register a new account for an empty private dashboard.

## Architecture
Streamlit (app.py, ui.py) with Plotly charts → Auth / Finance (auth.py, finance.py) → Database (db.py) → SQLite.
JWT uses HS256 with subject (user ID), issued-at and expiry (1 hour); secret is generated in memory unless JWT_SECRET is supplied in the environment. Restarting with a new secret invalidates existing sessions. Passwords use salted PBKDF2-HMAC-SHA256 (310,000 iterations). Service methods validate the token and use owner-scoped queries; composite foreign keys enforce category ownership. Parameterized queries prevent SQL injection. Amounts are stored in integer paisa to avoid floating-point rounding. PKR amounts are displayed in rupees.

## Business rules
- Income and expense must have positive amounts, date, type and owned category.
- Net balance = income − expenses. Savings = max(0, net balance).
- Budget utilization = expenses within the category's own inclusive date range / budget × 100.
- Status: Healthy below 100%; Reached at 100%; Exceeded above 100%. Zero limits rejected. Weekly, monthly or custom periods are supported by start/end dates.
- Categories referenced by transactions or budgets cannot be deleted until dependencies are removed.
- Optional recurring transactions and optional savings targets are not implemented. Actual savings are calculated.
- CSV export includes only current user's selected date range.

## Tests
```powershell
.venv\Scripts\python -m unittest discover -s tests -v
```
The Streamlit smoke test checks sign-in, five pages, charts, a live expense update and logout. Tests create a fresh temporary database each time and never touch demo data. GitHub Actions runs the same tests on pushes and PRs.

## Jury demo (90 seconds)
Use a fresh extraction and sign in as demo_alice. Keep the date filter on This month.

1. Show the PKR 29,500 net balance and the Transport budget at PKR 4,500 of 6,000.
2. Open **Record an expense against a budget**. Select Transport, enter 1,500 and record it. Transport reaches 100% and net balance becomes PKR 28,000.
3. Record another Transport expense of PKR 100. The budget now shows Exceeded, PKR 100 over limit. Net balance is PKR 27,900.
4. Open Reports. Show weekly totals, choose Last 3 months and export CSV.
5. Sign out and sign in as demo_bilal. His ledger has different totals. For a second rehearsal on Alice, delete the two rehearsal entries in Transactions.

For a jury-requested code change, open journal.css, change the statement heading size and save. For a business-rule change, show utilization() in finance.py and its boundary tests.

## Traceability
| Requirement | Module | Validation |
|---|---|---|
| FR01–02 accounts / JWT | auth.py | test_auth, test_hash |
| FR03 transactions | finance.py, app.py | test_workflow, test_amounts |
| FR04 categories | finance.py, db.py | test_isolation |
| FR05 budgets | finance.py | test_workflow |
| FR06 calculations | finance.py | test_totals, test_analytics |
| FR07 utilization | finance.py | test_budget_boundaries, test_workflow |
| FR08 analytics | finance.py | test_analytics |
| FR09 recurring | optional, not implemented | N/A |
| FR10 dashboard / privacy | app.py, auth.py, finance.py | test_isolation |
| FR11 export | finance.py | test_isolation |
| NFR portability, maintainability, reliability, integrity, privacy, traceability | README, layered modules and tests | all tests |

## Public GitHub submission
Extract the ZIP. From its Git-history directory run:
```bash
git clone fintrack.bundle FinTrack-repo
cd FinTrack-repo
gh auth login
git remote remove origin
gh repo create fintrack-hackathon --public --source=. --remote=origin --push
gh run list
```
Open the completed test run under Actions. Save its URL and a screenshot showing the passing job. Submit the public repository link, the Actions evidence, the source ZIP and the six-slide deck. If GitHub CLI is unavailable, create an empty public repository on GitHub and set origin to its HTTPS URL before pushing main.
