# Daily Report English Practice — Workflow Skill

A structured daily workflow that combines **work reporting** with **English speaking practice**. Designed for non-native English speakers in technical roles who want to improve spoken English through real work context.

> This is the reusable template. Your personal data lives outside the `skill/` folder.

---

## How It Works

The workflow runs in three phases, typically triggered at end of day (e.g., 6pm):

```
Phase A — Pre-report: AI reads your tasks + English history, generates a summary, prompts you to speak
Phase B — You speak: Describe your day's work in English (voice or text)
Phase C — Analysis: AI corrects your English, tracks progress, generates a professional daily report
```

**The magic**: Two hard things (work logging + language practice) become one easy habit.

---

## Directory Structure

```
your-project/
├── skill/                          # ← This folder — copy or fork me
│   ├── README.md                   # You're reading it
│   ├── instructions/
│   │   └── daily_checkin.md        # Core workflow instructions for AI agents
│   ├── data/
│   │   ├── tasks/tasks.json        # Example task board
│   │   ├── daily/                  # Example daily reports (no real data)
│   │   ├── english/english_progress.json  # Example English progress
│   │   └── reports/weekly/         # Example weekly report
│   ├── scripts/
│   │   ├── update_tasks_from_speech.py  # Extract new tasks from spoken reports
│   │   ├── gen_dashboard.py             # Generate HTML dashboard
│   │   └── generate_report.py           # Generate weekly/monthly reports
│   ├── dashboard.html             # Placeholder, overwritten by gen_dashboard.py
│   └── .gitignore
```

## Quick Start

### 1. Copy to Your Project

```bash
cp -r skill/ /path/to/your/project/
cd /path/to/your/project/
```

### 2. Customize Your Task Board

Edit `data/tasks/tasks.json` with your real tasks:

```json
{
  "tasks": [
    {
      "id": "PROJ-001",
      "name": "My real task",
      "category": "Security",
      "status": "active",
      "priority": "high",
      "created": "2026-01-10",
      "progress": "What has been done so far",
      "blocks": ["What is blocking me"],
      "plan": "Next steps"
    }
  ]
}
```

Task statuses: `active`, `in_progress`, `blocked`, `pending`, `backlog`, `done`

### 3. Set Up English Progress

Edit `data/english/english_progress.json`:

```json
{
  "current_level": {
    "fluency": 5.0,
    "grammar": 4.5,
    "vocabulary": 5.5,
    "overall": 5.0
  },
  "top_errors": [
    {"type": "past_tense", "count": 0, "trend": "new"},
    {"type": "word_choice", "count": 0, "trend": "new"}
  ],
  "level_label": "Elementary"
}
```

Initial scores should be your honest self-assessment (1-10).

### 4. Customize the Workflow Instructions

Open `instructions/daily_checkin.md` and edit:
- **Role setting**: Change the AI persona to match your culture and manager style
- **Task categories**: Adjust to your team's categories
- **Output format**: Tweak to fit your reporting needs

### 5. Run the Dashboard

```bash
python3 scripts/gen_dashboard.py
```

Open `dashboard.html` in your browser.

---

## Daily Usage

The workflow is designed to be triggered by an AI coding agent (like Codex) at end of day.

### Automation Setup (Codex Example)

1. Set a daily reminder (e.g., 6pm every weekday)
2. The agent reads `instructions/daily_checkin.md` and executes the three-phase workflow
3. Data is saved automatically to `data/daily/` and `data/english/`

### Manual Mode

No AI agent? You can still use the system:
1. At end of day, write your work in English as a text or voice note
2. Run `python3 scripts/gen_dashboard.py` to update your dashboard
3. Review your English progress trends weekly

---

## Example Workflow Walkthrough

See `data/daily/2026-01-12.json` and `data/daily/2026-01-13.json` for realistic examples.

### Phase A — What the AI Shows You

```
📋 Daily Briefing — Jan 12 (Mon) 18:00

🔴 Active Tasks:
PROJ-001 - Authentication system migration (Infrastructure) 🆕
PROJ-002 - Database performance optimization (Backend)

📈 English Progress Report
- Practice days: 2
- Current score: 5.5/10
- Top errors: Past tense (15x), Word choice (10x)
```

### Phase B — Your Reply (English)

> "Today I working on the authentication migration. The user login flow is work in staging. But I find a token refresh problem..."

### Phase C — What You Get Back

**English Analysis:**
- 5-6 sentence-level corrections with grammar type and explanation
- Score comparison (fluency, grammar, vocabulary)
- Level assessment with improvement focus
- Top 3 error types with learning tips
- Recommended work expressions

**Daily Report:**
- Professional English report ready to share with your team
- Bold keywords, status labels, blockers, and next steps

---

## Level Guide

| Score | Level | What It Means |
|-------|-------|---------------|
| 0-4 | Basic | Can produce simple phrases, frequent breakdowns |
| 4-6 | Elementary | Can describe work with errors, understood with effort |
| 6-7 | Intermediate | Can discuss complex topics, errors do not block understanding |
| 7-8 | Upper Intermediate | Mostly natural, occasional errors in unfamiliar topics |
| 8-9 | Advanced | Near-native, minor errors under pressure |
| 9-10 | Fluent | Professional-level English for any work context |

---

## Scripts Reference

### gen_dashboard.py
Generates a self-contained HTML dashboard with:
- Task overview (priority groups, status badges)
- English score ring + trend chart
- Error distribution bars
- Daily check-in timeline
- Learning tips

```bash
python3 scripts/gen_dashboard.py
```

### update_tasks_from_speech.py
Reads the latest daily report and merges spoken tasks into `tasks.json`:
- Matches existing tasks by name (fuzzy)
  - Updates progress/status/blocks on matched tasks
  - Auto-generates SPOKEN-NNN IDs for new tasks

```bash
python3 scripts/update_tasks_from_speech.py
```

### generate_report.py
Generates weekly, monthly, quarterly, or yearly summary reports:

```bash
# Weekly report (covers the week of the given date)
python3 scripts/generate_report.py --type weekly --end 2026-01-12

# Monthly report
python3 scripts/generate_report.py --type monthly --year 2026 --month 1

# Save to custom path
python3 scripts/generate_report.py --type weekly --end 2026-01-12 --out my-report.md
```

Reports are saved to `data/reports/{weekly,monthly,...}/`.

---

## Data Format Reference

### Daily Report (`data/daily/YYYY-MM-DD.json`)

```json
{
  "date": "2026-01-12",
  "tasks": [
    {
      "id": "PROJ-001",
      "name": "Task name",
      "status": "active|in_progress|blocked|done",
      "progress": "Detailed progress description",
      "blocks": ["Blocker description"],
      "plan": "Plan for next day"
    }
  ],
  "english_raw": "User spoken English (both rounds)",
  "english_corrections": [
    {
      "original": "original sentence",
      "corrected": "corrected sentence",
      "type": "past_tense|word_choice|article",
      "explanation": "Chinese explanation"
    }
  ],
  "english_score": {"fluency": 5.5, "grammar": 5.0, "vocabulary": 6.0, "overall": 5.5},
  "improvement_tips": ["Tip 1", "Tip 2"],
  "english_practice": true,
  "note": "Brief summary"
}
```

---

## Customization Guide

### Change the Manager Persona

Edit `instructions/daily_checkin.md` section 0:

```markdown
### 0. 角色设定
在整个对话中，你扮演用户的[你的角色]。语气[你想要的感觉]。
```

### Change Task Categories

Your `tasks.json` `category` field is flexible. Common categories:
- Infrastructure, Backend, Frontend
- Security, SOC and Logging, Vulnerability Management
- SAE and Gate Review, Audit and Compliance
- Reporting, Documentation, Cloud Security

### Change English Error Types

Standard error types used by the system:
- `past_tense` — Incorrect past tense usage
- `word_choice` — Wrong word selected
- `article` — a/an/the errors
- `missing_verb` — Sentence without a main verb
- `preposition` — Wrong or missing preposition
- `subject_verb_agreement` — Singular/plural mismatch
- `connector` — Missing or wrong connecting words

---

## Contributing

Pull requests welcome! Ideas for improvement:
- Support for voice-to-text input
- Additional language targets (Japanese, German, etc.)
- Calendar integration for automatic reminders
- Mobile-friendly dashboard theme

---

## License

MIT
