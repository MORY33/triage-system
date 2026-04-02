TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_similar_issues",
            "description": (
                "Wyszukaj podobne istniejące zgłoszenia (otwarte i zamknięte) po słowach kluczowych. "
                "Używaj zawsze przed podjęciem decyzji o grupowaniu."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "2-4 słów kluczowych opisujących problem "
                            "(np. 'brama garaż', 'przeciek sufit klatka'). "
                            "Wyszukiwarka dzieli na słowa i szuka dopasowań."
                        ),
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_sender_history",
            "description": "Pobierz historię wszystkich wiadomości i zgłoszeń od tego nadawcy.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sender": {
                        "type": "string",
                        "description": "Adres email lub numer telefonu nadawcy",
                    }
                },
                "required": ["sender"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "extract_deadline",
            "description": (
                "Zapisz deadline wyodrębniony z wiadomości. "
                "Wywołaj DOPIERO po create_issue lub link_to_issue."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "deadline_date": {
                        "type": "string",
                        "description": "Data w formacie YYYY-MM-DD",
                    },
                    "description": {
                        "type": "string",
                        "description": "Opis: co musi się stać przed tym terminem",
                    },
                },
                "required": ["deadline_date", "description"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escalate_priority",
            "description": (
                "Eskaluj priorytet istniejącego zgłoszenia z powiadomieniem. "
                "Używaj gdy nowa informacja uzasadnia wyższy priorytet."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "issue_id": {"type": "integer"},
                    "new_priority": {
                        "type": "string",
                        "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                    },
                    "reason": {"type": "string", "description": "Powód eskalacji"},
                },
                "required": ["issue_id", "new_priority", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "link_to_issue",
            "description": (
                "Powiąż bieżącą wiadomość z istniejącym zgłoszeniem. "
                "AKCJA TERMINALNA — wywołaj gdy wiadomość dotyczy tej samej sprawy."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "issue_id": {
                        "type": "integer",
                        "description": "ID istniejącego zgłoszenia",
                    },
                    "reasoning": {
                        "type": "string",
                        "description": "Krótkie uzasadnienie po polsku (1-2 zdania): dlaczego ta wiadomość należy do tego zgłoszenia.",
                    },
                    "updated_draft_reply": {
                        "type": "string",
                        "description": "Zaktualizowana odpowiedź uwzględniająca nową wiadomość (format wg sekcji reply_format w instrukcji systemowej).",
                    },
                },
                "required": ["issue_id", "reasoning"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_issue",
            "description": (
                "Utwórz nowe zgłoszenie dla tej wiadomości. "
                "AKCJA TERMINALNA — wywołaj gdy żadne istniejące zgłoszenie nie pasuje."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Zwięzły tytuł (max 60 znaków, po polsku)",
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                    },
                    "category": {
                        "type": "string",
                        "enum": ["MAINTENANCE", "FINANCE", "ADMIN", "COMPLAINT"],
                    },
                    "sender_type": {
                        "type": "string",
                        "enum": ["RESIDENT", "VENDOR", "BOARD"],
                    },
                    "suggested_action": {
                        "type": "string",
                        "description": "Zalecana akcja dla administratora",
                    },
                    "draft_reply": {
                        "type": "string",
                        "description": "Profesjonalna odpowiedź do nadawcy (format wg sekcji reply_format w instrukcji systemowej).",
                    },
                    "reasoning": {
                        "type": "string",
                        "description": (
                            "Uzasadnienie po polsku (2-4 zdania): "
                            "1) wynik get_sender_history, "
                            "2) czy znaleziono podobne zgłoszenia, "
                            "3) dlaczego ta kategoria i priorytet."
                        ),
                    },
                },
                "required": [
                    "title", "priority", "category", "sender_type",
                    "suggested_action", "draft_reply", "reasoning",
                ],
            },
        },
    },
]
