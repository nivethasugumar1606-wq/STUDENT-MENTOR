# SIET-LMS + InternHub (merged)

| Page          | Source | URL                                  |
|---------------|--------|--------------------------------------|
| Home          | A      | http://localhost:5000  (tab "Home")   |
| My Courses    | A      | http://localhost:5000  (tab "My Courses") |
| Mock Interview| A      | http://localhost:5000  (tab "Mock Interview") |
| InternHub     | B      | http://localhost:5000  (tab "InternHub") |

Open **http://localhost:5000** only. Run with `START_ALL.bat` (Windows) or `./start_all.sh`.

Two backends run side by side (one per original project):
- `backend/`            Flask  -> port 5000 (serves siet_lms.html, /api/v1/*)
- `internhub_backend/`  Express-> port 5001 (/api/*; InternHub frontend calls this)

InternHub's frontend lives in `internhub/` and is shown inside the main page in an iframe,
so its CSS/JS (which share many class and function names with A) cannot conflict with A.
Standalone InternHub is also available at http://localhost:5001.
Old patch/test scripts from B are in `internhub/_dev_scripts/`.
