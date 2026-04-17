from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from sqlmodel import Session, select

from models import Deadline, Issue, PriorityEnum


@dataclass
class VoiceSkill:
    name: str
    description: str
    parameters: dict
    execute: Callable


def _exec_change_priority(args: dict, session: Session) -> tuple[str, int | None]:
    issue_id = args.get("issue_id")
    new_priority = args.get("new_priority", "").upper()
    if not issue_id:
        return "Nie podano ID zgłoszenia.", None
    issue = session.get(Issue, issue_id)
    if not issue:
        return f"Nie znaleziono zgłoszenia #{issue_id}.", None
    issue.priority = PriorityEnum(new_priority)
    issue.updated_at = datetime.utcnow()
    session.add(issue)
    session.commit()
    return f"Zmieniono priorytet zgłoszenia #{issue_id} ({issue.title}) na {new_priority}.", issue_id


def _exec_close_issue(args: dict, session: Session) -> tuple[str, int | None]:
    issue_id = args.get("issue_id")
    if not issue_id:
        return "Nie podano ID zgłoszenia.", None
    issue = session.get(Issue, issue_id)
    if not issue:
        return f"Nie znaleziono zgłoszenia #{issue_id}.", None
    issue.status = "RESOLVED"
    issue.updated_at = datetime.utcnow()
    session.add(issue)
    session.commit()
    return f"Zamknięto zgłoszenie #{issue_id}: {issue.title}.", issue_id


def _exec_add_note(args: dict, session: Session) -> tuple[str, int | None]:
    issue_id = args.get("issue_id")
    note = args.get("note", "")
    if not issue_id:
        return "Nie podano ID zgłoszenia.", None
    issue = session.get(Issue, issue_id)
    if not issue:
        return f"Nie znaleziono zgłoszenia #{issue_id}.", None
    issue.ai_reasoning += (
        f"\n\n📝 Notatka admina ({datetime.utcnow().strftime('%d.%m %H:%M')}): {note}"
    )
    issue.updated_at = datetime.utcnow()
    session.add(issue)
    session.commit()
    return f"Dodano notatkę do zgłoszenia #{issue_id}: {note[:60]}.", issue_id


def _exec_create_issue(args: dict, session: Session) -> tuple[str, int | None]:
    issue = Issue(
        title=args.get("title", "Zgłoszenie głosowe")[:60],
        priority=PriorityEnum(args.get("priority", "MEDIUM")),
        category=args.get("category", "MAINTENANCE"),
        sender_type="BOARD",
        ai_reasoning=f"Zgłoszenie utworzone komendą głosową: {args.get('description', '')}",
        suggested_action=args.get("suggested_action", "Do weryfikacji przez administratora."),
        message_count=0,
    )
    session.add(issue)
    session.commit()
    return f"Utworzono zgłoszenie #{issue.id}: {issue.title} [{issue.priority.value}].", issue.id


def _exec_call_vendor(args: dict, session: Session) -> tuple[str, int | None]:
    issue_id = args.get("issue_id")
    vendor_type = args.get("vendor_type", "wykonawca")
    note = f"🔧 Wezwano {vendor_type} ({datetime.utcnow().strftime('%d.%m %H:%M')})"
    if args.get("location"):
        note += f" do: {args['location']}"
    if issue_id:
        issue = session.get(Issue, issue_id)
        if issue:
            issue.ai_reasoning += f"\n\n{note}"
            issue.updated_at = datetime.utcnow()
            session.add(issue)
            session.commit()
            return f"Zanotowano wezwanie {vendor_type} dla zgłoszenia #{issue_id}.", issue_id
    return f"Zanotowano: {note}. Przypisz do zgłoszenia ręcznie.", None


def _exec_get_summary(_args: dict, session: Session) -> tuple[str, int | None]:
    open_issues = session.exec(
        select(Issue).where(Issue.status == "OPEN")
    ).all()
    if not open_issues:
        return "Brak otwartych zgłoszeń.", None
    critical = [i for i in open_issues if i.priority == PriorityEnum.CRITICAL]
    high = [i for i in open_issues if i.priority == PriorityEnum.HIGH]
    summary = (
        f"Otwartych zgłoszeń: {len(open_issues)}. "
        f"Krytycznych: {len(critical)}. "
        f"Wysokich: {len(high)}."
    )
    if critical:
        summary += " Krytyczne: " + "; ".join(i.title for i in critical[:3]) + "."
    return summary, None


def _exec_get_issue_status(args: dict, session: Session) -> tuple[str, int | None]:
    issue_id = args.get("issue_id")
    if not issue_id:
        return "Nie podano ID zgłoszenia.", None
    issue = session.get(Issue, issue_id)
    if not issue:
        return f"Nie znaleziono zgłoszenia #{issue_id}.", None
    return (
        f"Zgłoszenie #{issue_id}: {issue.title}. "
        f"Status: {issue.status}. "
        f"Priorytet: {issue.priority.value}. "
        f"Wiadomości: {issue.message_count}. "
        f"Sugerowana akcja: {issue.suggested_action}"
    ), issue_id


SKILLS: list[VoiceSkill] = [
    VoiceSkill(
        name="change_priority",
        description="Zmień priorytet zgłoszenia",
        parameters={
            "type": "object",
            "properties": {
                "issue_id": {"type": "integer", "description": "ID zgłoszenia"},
                "new_priority": {
                    "type": "string",
                    "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                    "description": "Nowy priorytet",
                },
            },
            "required": ["issue_id", "new_priority"],
        },
        execute=_exec_change_priority,
    ),
    VoiceSkill(
        name="close_issue",
        description="Zamknij zgłoszenie jako rozwiązane",
        parameters={
            "type": "object",
            "properties": {
                "issue_id": {"type": "integer", "description": "ID zgłoszenia do zamknięcia"},
            },
            "required": ["issue_id"],
        },
        execute=_exec_close_issue,
    ),
    VoiceSkill(
        name="add_note",
        description="Dodaj notatkę do zgłoszenia",
        parameters={
            "type": "object",
            "properties": {
                "issue_id": {"type": "integer", "description": "ID zgłoszenia"},
                "note": {"type": "string", "description": "Treść notatki"},
            },
            "required": ["issue_id", "note"],
        },
        execute=_exec_add_note,
    ),
    VoiceSkill(
        name="create_issue",
        description="Utwórz nowe zgłoszenie z opisu głosowego",
        parameters={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Tytuł zgłoszenia (max 60 znaków)"},
                "description": {"type": "string", "description": "Opis problemu"},
                "priority": {
                    "type": "string",
                    "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                },
                "category": {
                    "type": "string",
                    "enum": ["MAINTENANCE", "FINANCE", "ADMIN", "COMPLAINT"],
                },
                "suggested_action": {"type": "string"},
            },
            "required": ["title", "priority", "category"],
        },
        execute=_exec_create_issue,
    ),
    # VoiceSkill(
    #     name="call_vendor",
    #     description="Wezwij wykonawcę (hydraulik, elektryk, ślusarz, firma sprzątająca)",
    #     parameters={
    #         "type": "object",
    #         "properties": {
    #             "vendor_type": {
    #                 "type": "string",
    #                 "description": "Typ wykonawcy (np. hydraulik, elektryk, ślusarz)",
    #             },
    #             "location": {
    #                 "type": "string",
    #                 "description": "Lokalizacja (np. budynek B, klatka 2)",
    #             },
    #             "issue_id": {
    #                 "type": "integer",
    #                 "description": "ID powiązanego zgłoszenia (opcjonalnie)",
    #             },
    #         },
    #         "required": ["vendor_type"],
    #     },
    #     execute=_exec_call_vendor,
    # ),
    VoiceSkill(
        name="get_summary",
        description="Podsumowanie otwartych zgłoszeń — liczba, krytyczne, pilne",
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
        },
        execute=_exec_get_summary,
    ),
    VoiceSkill(
        name="get_issue_status",
        description="Sprawdź status konkretnego zgłoszenia",
        parameters={
            "type": "object",
            "properties": {
                "issue_id": {"type": "integer", "description": "ID zgłoszenia"},
            },
            "required": ["issue_id"],
        },
        execute=_exec_get_issue_status,
    ),
]

_SKILL_MAP = {s.name: s for s in SKILLS}

SKILL_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": skill.name,
            "description": skill.description,
            "parameters": skill.parameters,
        },
    }
    for skill in SKILLS
]
