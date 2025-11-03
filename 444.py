from __future__ import annotations

import argparse
import html
import os
import sys
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Iterable, List, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

import language_tool_python
from language_tool_python.utils import LanguageToolError
from requests import RequestException

BASE_URL = "https://444.hu/"


@dataclass
class GrammarIssue:
    article_url: str
    article_title: str
    message: str
    sentence: str
    suggestions: List[str]
    rule_id: str
    rule_url: Optional[str]


def fetch_page(url: str) -> str:
    """Letölt egy weboldalt és visszaadja a HTML tartalmat."""

    response = requests.get(url, timeout=20)
    response.raise_for_status()
    return response.text


def extract_article_links(html_text: str, limit: int) -> List[str]:
    """Kilistázza a címlapról az egyedi cikk linkeket."""

    soup = BeautifulSoup(html_text, "html.parser")
    links: list[str] = []
    seen = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        if href.startswith("#"):
            continue
        absolute = urljoin(BASE_URL, href)
        if not absolute.startswith(BASE_URL):
            continue
        if absolute in seen:
            continue
        seen.add(absolute)
        links.append(absolute)
        if len(links) >= limit:
            break
    return links


def extract_article_text(html_text: str) -> tuple[str, str]:
    """Visszaadja a cikk címét és fő szövegét."""

    soup = BeautifulSoup(html_text, "html.parser")
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else "444 cikk"

    article = soup.find("article")
    if article:
        paragraphs = article.find_all("p")
    else:
        paragraphs = soup.find_all("p")
    texts = [p.get_text(" ", strip=True) for p in paragraphs if p.get_text(strip=True)]
    text = "\n".join(texts)
    return title, text


def _create_tool():
    try:
        return language_tool_python.LanguageTool("hu")
    except (RequestException, LanguageToolError):
        try:
            return language_tool_python.LanguageToolPublicAPI("hu")
        except Exception as exc:  # pragma: no cover - csak diagnosztikához
            raise RuntimeError(
                "Nem sikerült csatlakozni a LanguageTool szolgáltatáshoz."
            ) from exc


def find_grammar_issues(text: str, tool, article_url: str, article_title: str) -> Iterable[GrammarIssue]:
    matches = tool.check(text)
    seen: set[tuple[str, str]] = set()
    for match in matches:
        sentence = match.context.strip()
        key = (match.message, sentence)
        if key in seen:
            continue
        seen.add(key)
        yield GrammarIssue(
            article_url=article_url,
            article_title=article_title,
            message=match.message,
            sentence=sentence,
            suggestions=list(match.replacements),
            rule_id=match.ruleId,
            rule_url=getattr(match, "ruleUrl", None),
        )


def format_issues_for_cli(issues: List[GrammarIssue]) -> str:
    lines: list[str] = []
    for issue in issues:
        article_line = f"Cikk: {issue.article_title} ({issue.article_url})"
        message_line = f"Hiba: {issue.message}"
        sentence_line = f"Mondat: {issue.sentence}"
        suggestions = ", ".join(issue.suggestions) if issue.suggestions else "(nincs javaslat)"
        suggestions_line = f"Javaslat: {suggestions}"
        rule_line = f"Szabály: {issue.rule_id}"
        if issue.rule_url:
            rule_line += f" ({issue.rule_url})"
        lines.extend([article_line, message_line, sentence_line, suggestions_line, rule_line, ""])
    return "\n".join(lines)


def build_html_email(issues: List[GrammarIssue]) -> str:
    rows = []
    for issue in issues:
        suggestions = ", ".join(issue.suggestions) if issue.suggestions else "(nincs javaslat)"
        article_link = f'<a href="{html.escape(issue.article_url)}">{html.escape(issue.article_title)}</a>'
        rule_html = (
            f'<a href="{html.escape(issue.rule_url)}">{html.escape(issue.rule_id)}</a>'
            if issue.rule_url
            else html.escape(issue.rule_id)
        )
        rows.append(
            "<tr>"
            f"<td>{article_link}</td>"
            f"<td>{html.escape(issue.message)}</td>"
            f"<td>{html.escape(issue.sentence)}</td>"
            f"<td>{html.escape(suggestions)}</td>"
            f"<td>{rule_html}</td>"
            "</tr>"
        )
    table_rows = "".join(rows) if rows else "<tr><td colspan='5'>Nincs találat.</td></tr>"
    return (
        "<html><body>"
        "<h2>444.hu grammatikai hibák jelentés</h2>"
        "<table border='1' cellpadding='6' cellspacing='0' style='border-collapse:collapse;'>"
        "<thead><tr><th>Cikk</th><th>Hiba</th><th>Teljes mondat</th><th>Javaslatok</th><th>Szabály</th></tr></thead>"
        f"<tbody>{table_rows}</tbody>"
        "</table>"
        "</body></html>"
    )


def send_email(subject: str, html_body: str, sender: str, recipients: List[str], password: str) -> None:
    if not recipients:
        raise ValueError("Legalább egy címzettet meg kell adni az e-mail küldéséhez.")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = ", ".join(recipients)
    message.set_content("A grammatikai hibák listáját HTML formátumban mellékeljük.")
    message.add_alternative(html_body, subtype="html")

    import smtplib

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(sender, password)
        smtp.send_message(message)


def parse_arguments(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="444.hu cikkek grammatikai hibáinak listázása és opcionális e-mail küldése."
    )
    parser.add_argument(
        "--max-articles",
        type=int,
        default=5,
        help="Ennyi friss cikket vizsgálunk meg a címlapról (alapértelmezés: 5).",
    )
    parser.add_argument(
        "--max-errors",
        type=int,
        default=50,
        help="Legfeljebb ennyi hibát listázunk összesen (alapértelmezés: 50).",
    )
    parser.add_argument(
        "--send-email",
        action="store_true",
        help="Ha megadod, a találatokat HTML formátumban e-mailben is elküldjük.",
    )
    parser.add_argument(
        "--recipients",
        help="Vesszővel elválasztott e-mail címek listája. Ha nincs megadva, a GRAMMAR_REPORT_RECIPIENTS környezeti változóból olvassuk ki.",
    )
    parser.add_argument(
        "--gmail-user",
        help="Gmail felhasználó (alapértelmezés: GMAIL_USERNAME környezeti változó).",
    )
    parser.add_argument(
        "--gmail-app-password",
        help="Gmail alkalmazás jelszó (alapértelmezés: GMAIL_APP_PASSWORD környezeti változó).",
    )
    return parser.parse_args(argv)


def resolve_recipients(argument_value: Optional[str]) -> List[str]:
    if argument_value:
        raw = argument_value
    else:
        raw = os.getenv("GRAMMAR_REPORT_RECIPIENTS", "")
    recipients = [item.strip() for item in raw.split(",") if item.strip()]
    return recipients


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_arguments(argv)

    try:
        homepage_html = fetch_page(BASE_URL)
    except Exception as exc:
        print(f"Nem sikerült letölteni a címlapot: {exc}")
        return 1

    links = extract_article_links(homepage_html, limit=args.max_articles)
    if not links:
        print("Nem találtunk cikk linkeket a címlapon.")
        return 1

    try:
        tool = _create_tool()
    except RuntimeError as exc:
        print(exc)
        return 1

    issues: list[GrammarIssue] = []
    for link in links:
        try:
            article_html = fetch_page(link)
            title, text = extract_article_text(article_html)
        except Exception as exc:
            print(f"Hiba a(z) {link} cikk feldolgozásakor: {exc}")
            continue

        if not text.strip():
            continue

        for issue in find_grammar_issues(text, tool, link, title):
            issues.append(issue)
            if len(issues) >= args.max_errors:
                break
        if len(issues) >= args.max_errors:
            break

    if not issues:
        print("Nem találtunk grammatikai hibát az elemzett cikkekben.")
    else:
        print("Talált grammatikai hibák:\n")
        print(format_issues_for_cli(issues))

    if args.send_email:
        recipients = resolve_recipients(args.recipients)
        gmail_user = args.gmail_user or os.getenv("GMAIL_USERNAME")
        gmail_password = args.gmail_app_password or os.getenv("GMAIL_APP_PASSWORD")

        if not gmail_user or not gmail_password:
            print("Hiányoznak a Gmail bejelentkezési adatok (GMAIL_USERNAME és GMAIL_APP_PASSWORD).")
            return 1

        try:
            html_body = build_html_email(issues)
            send_email(
                subject="444.hu grammatikai hibák jelentés",
                html_body=html_body,
                sender=gmail_user,
                recipients=recipients,
                password=gmail_password,
            )
            print("E-mail sikeresen elküldve.")
        except Exception as exc:
            print(f"Nem sikerült elküldeni az e-mailt: {exc}")
            return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
