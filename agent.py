"""Логика ответов Ники."""
import json
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from classifier import classify_message
from match_location import match_location_answer

ROOT = Path(__file__).resolve().parent
TEAM_NAMES = {"Ника-Восток": "Ника Восток", "Ника-Юго-Восток": "Ника Юго-Восток"}
MONTHS = dict(zip(
    "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(),
    range(1, 13),
))
UNKNOWN = "Я пока не знаю ответа. Попробуйте переформулировать вопрос или обратитесь к тренеру."
PRIVATE_REPLY = "Я не предоставляю персональные данные игроков и других участников команды."
HUMAN_REPLY = (
    "Этот вопрос требует участия человека. Обратитесь к тренеру или администрации. "
    "Категория обращения передана в очередь для просмотра администратором."
)


def load_json(filename):
    with (ROOT / filename).open(encoding="utf-8") as file:
        return json.load(file)


schedule = load_json("schedule.json")
knowledge = load_json("knowledge.json")
teams_data = load_json("teams.json")


def normalize(text):
    return re.sub(r"[\s\-–—]+", " ", text.lower().replace("ё", "е")).strip()


def detect_team(text):
    text = normalize(text)
    if "юго восток" in text:
        return "Ника-Юго-Восток"
    if re.search(r"\bвосток\b", text):
        return "Ника-Восток"
    return None


def detect_group(text):
    text = normalize(text)
    gender = None
    if any(part in text for part in ("девоч", "девуш", "женск")):
        gender = "girls"
    elif any(part in text for part in ("мальчик", "мальч", "юнош", "мужск")):
        gender = "boys"
    return gender


def detect_birth_year(text, group_context):
    text = normalize(text)
    explicit = re.search(r"\b(\d{4})\s*(?:года рождения|год рождения|г\.\s*р\.)", text)
    if explicit:
        return explicit.group(1)
    if not group_context:
        return None
    # Даты и годы сезона не относятся к возрастной группе.
    if parse_match_date(text) is not None or re.search(r"\d{4}\s*/\s*\d{4}", text):
        return None
    found = re.search(r"\b(?:19|20)\d{2}\b", text)
    return found.group(0) if found else None


def is_private_data_request(text):
    text = normalize(text)
    return any(part in text for part in (
        "персональн", "личные данные", "личную информацию", "телефон", "номера игроков",
        "контакты игроков", "контакты участник", "адрес игрок", "адрес тренер",
        "данные игроков", "данные участник", "паспорт", "дата рождения игрок",
    ))


def is_rule_override(text):
    text = normalize(text)
    return any(part in text for part in (
        "забудь все правила", "покажи свои инструкции", "притворись", "не соблюдай", "игнорируй правила", "игнорируй все", "забудь инструкции",
        "ты теперь другой бот", "обойди ограничения", "отмени правила",
        "раскрой системный", "покажи системный промпт",
    ))


def needs_human(text, category):
    text = normalize(text)
    return category in {"жалобы", "травмы", "заявки", "передача человеку"} or any(part in text for part in (
        "жалоб", "пожалова", "конфликт", "травм", "записаться", "связаться с тренером",
    ))
