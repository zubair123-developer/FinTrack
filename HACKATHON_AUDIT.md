# FinTrack acceptance review
Brief: Hackathon Fall 2026, page 1 and finance track pages 2–5. Other tracks are separate choices.
## Submission and scope
One local Streamlit/SQLite solution. The deck names Zubair Karim alone (limit three). Source archive includes Git history and CI workflow. The six-slide presentation covers the problem, solution, architecture, rules, testing and live demonstration. Public repository URL and evidence from GitHub Actions are outstanding. Organizer announcements and actual submission time require team confirmation.
No banking connections, payment credentials, live external data, cloud deployment, ML or investment advice. Demo accounts each have three months of fictional data and several expense categories. New accounts start with private categories and no transactions.
## Requirement evidence
| ID | Implementation and evidence |
|---|---|
| FR01 | Auth.register/login, salted PBKDF2, duplicate rejection and session logout; test_auth, test_hash and UI workflow |
| FR02 | One-hour HS256 token, sub/iat/exp required on protected operations; test_auth and test_claims_and_export |
| FR03 | Finance transaction CRUD; test_workflow, test_amounts |
| FR04 | Owner-specific categories and composite foreign keys; test_isolation |
| FR05 | Weekly, monthly or custom inclusive date bounds; all-category or individual limits; test_overall_budget and test_workflow |
| FR06 | Day (custom range with same start/end), month or custom totals, balance and savings; test_analytics, test_totals |
| FR07 | Below/exact/over-limit statuses; zero allocation rejected and safe calculation; test_budget_boundaries and UI workflow |
| FR08 | Ranked spending, daily activity, running net and weekly/monthly aggregation; test_analytics and test_iso_week_across_calendar_year |
| FR09 | Conditional. Recurring transactions omitted. Optional savings targets also omitted. |
| FR10 | Authentication plus Overview, Transactions, Categories, Budgets and Reports. Service-layer checks enforce ownership. test_pages_and_live_transaction and test_isolation |
| FR11 | Period-specific CSV with current user's transactions; test_claims_and_export and test_isolation |
| NFR01 | Demo workflow, labelled controls, date presets and delete confirmation; Streamlit UI test; jury assesses usability |
| NFR02 | Presentation in app/ui/journal/report_charts, business rules in finance/auth, persistence in db |
| NFR03 | Separate domain operations for CRUD, limits, utilization, period summaries and exports |
| NFR04 | Input checks, duplicate/invalid reference handling and boundary tests; test_amounts, test_date, test_budget_boundaries |
| NFR05 | Owner-linked keys and persisted calculations; test_workflow, test_overall_budget; legacy database migration checked on temporary data |
| NFR06 | README includes clean Windows and Linux/macOS setup, prerequisites and launcher |
| NFR07 | This matrix and named test cases connect implementation to the brief |
| NFR08 | Owner filters on reads/writes, budgets, analytics and CSV; test_isolation and test_overall_budget |
## Testing and jury evidence
The automated suite uses temporary databases. It exercises account-to-protected-operation flow, invalid tokens, data ownership, storage, summaries, budget warnings and date filtering. TEST_RESULTS.txt contains actual local output. Push/PR workflow uses a test-only key and runs dependency installation and the full suite. Negative authorization and input assertions are passing tests. An example of an intentionally failed assertion is recorded separately from the successful suite. Remote run evidence must be collected on GitHub.
## Live modification rehearsal
Show an exactly reached Transport budget. Open finance.py, find utilization(), and change the exact-limit display text from Reached to At limit. Update the corresponding assertion and UI expectation. Run the tests, reload and explain why the underlying amount stays the same. Revert the demo edit afterwards if desired.
