"""Ready-made sets of snippets a user can add with one click. Each pack becomes its own group."""
from __future__ import annotations

from typing import Dict, List

PACKS: Dict[str, List[str]] = {
    "Fill-in templates": [
        "Hi {{ask:Name}},\n\nThanks for your message about order {{ask:Order number}}. I'm looking into it and will reply by {{date+2}}.\n\nBest regards,\n{{ask:Your name|Support team}}",
        "Invoice {{ask:Invoice number}} for {{ask:Amount}} is due on {{date+14}}. Please let me know if anything is unclear.",
        "Meeting with {{ask:Who}} on {{ask:Day}} at {{ask:Time|10:00}}.\nAgenda:\n- \n- ",
        "Quick reminder: {{ask:What}} is due {{date+7}}.",
        "Standup {{date}} ({{weekday}}):\n- Yesterday: {{ask:Yesterday}}\n- Today: {{ask:Today}}\n- Blockers: {{ask:Blockers|none}}",
    ],
    "Everyday replies": [
        "Thanks for reaching out! I'll get back to you shortly.",
        "Could you send me a bit more detail so I can help?",
        "Thank you for your patience. We're looking into this and will update you soon.",
        "Sounds good, let's do it.",
        "I'm out of the office until [date]. I'll reply as soon as I'm back.",
        "Best regards,\n[Your name]",
        "Daily update ({{date}}):\n- Done:\n- Next:\n- Blockers:",
        "Meeting notes, {{date}} {{time}}\n\nAttendees:\nDecisions:\nNext steps:",
    ],
    "AI prompts": [
        "Explain this in simple words, then give one short example:",
        "Summarize the text below in 5 bullet points:",
        "Rewrite this to be clearer and shorter. Keep my tone:",
        "Find the bugs in this code and explain each fix:",
        "Act as a careful reviewer. List what is unclear or risky in the text below:",
        "Translate to English and keep the formatting:",
    ],
    "Developer commands": [
        "git status",
        "git log --oneline --graph --decorate -20",
        "git stash && git pull --rebase && git stash pop",
        "docker ps -a",
        "docker compose up -d --build",
        "tar -czf backup.tar.gz folder/",
        "netstat -ano | findstr :PORT",
        "python -m venv .venv",
    ],
    "Security testing (authorized only)": [
        "curl -i -s -k https://{{target}}/",
        "subfinder -d {{target}} -silent | httpx -silent",
        "<script>alert(document.domain)</script>",
        "\"><img src=x onerror=alert(1)>",
        "' OR '1'='1' -- ",
        "{{7*7}}",
        "Summary:\n\nSteps to reproduce:\n1. \n2. \n\nImpact:\n\nSuggested fix:",
    ],
}
