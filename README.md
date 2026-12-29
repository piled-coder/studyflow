# StudyFlow

**A simple, offline-first study planner for students.**

Organise subjects, assignments, exam dates and focused study sessions. Your data stays in a local SQLite database on your device.

## Features
- Organise your semester by subject and colour.
- Add tasks, due dates and priorities; mark tasks complete.
- Keep exam dates and countdowns in one place.
- Log study sessions and see your total study time.
- View a dashboard of pending work and recent activity.
- No account, cloud sync, analytics or external service required.

## Requirements
- Python 3.10 or newer
- A modern web browser

No third-party Python packages are required.

## Run locally
```bash
git clone https://github.com/piled-coder/studyflow.git
cd studyflow
python -m studyflow
```
Open http://127.0.0.1:8000 in your browser.

The database is created at `~/.studyflow/studyflow.db`. To choose a different location:

**Windows PowerShell**
```powershell
$env:STUDYFLOW_DB = "$PWD\studyflow.db"
python -m studyflow
```

**macOS / Linux**
```bash
STUDYFLOW_DB="$PWD/studyflow.db" python -m studyflow
```

Choose another port with `python -m studyflow --port 8080`. Stop the server with Ctrl+C.

## Run tests
```bash
python -m unittest discover -s tests -v
```

## Privacy and backups
StudyFlow runs locally and does not transmit study data. Back up your SQLite database file if you need to preserve your planner across devices or reinstallations.

## Project status
StudyFlow is an initial usable release. Contributions, bug reports and ideas are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
MIT. See [LICENSE](LICENSE).
