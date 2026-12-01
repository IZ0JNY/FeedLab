"""Add the «buy me a coffee» PayPal buttons (sponsor tiers) at the end of release notes.

Tiers and texts come from feedlab/donate.py (loaded by path: the release runner has no numpy). The PayPal
account comes from the PAYPAL_ACCOUNT environment variable (repository variable); without it the notes are
printed unchanged. Running it again replaces the section instead of adding a second one.
Usage: python3 tools/release_notes_donate.py NOTES.md > notes.md
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from urllib.parse import quote

_spec = importlib.util.spec_from_file_location("feedlab_donate", Path(__file__).resolve().parent.parent / "feedlab" / "donate.py")
donate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(donate)

MARK = "<!-- feedlab-donate -->"


def badges(account: str) -> str:
    """One row of small bilingual buttons: «Alluminio · Aluminium», «Ottone · Brass» …"""
    out = []
    for it, en, colour, amount in donate.TIERS:
        label = f"{it} · {en}"
        img = f"https://img.shields.io/badge/{quote(label, safe='')}-{colour.lstrip('#')}?logo=paypal&logoColor=white"
        out.append(f"[![Sponsor {label}]({img})]({donate.url(amount, account)})")
    return " ".join(out)


def donate_section(account: str) -> str:
    return (f"{MARK}\n---\n\n### ☕ Offrimi un caffè / Buy me a coffee\n\n"
            f"{donate.TEXT_IT}  \n*{donate.TEXT_EN}*\n\n{badges(account)}\n")


def with_donate(notes: str, account: str) -> str:
    notes = notes.split(MARK)[0].rstrip()
    return notes + ("\n\n" + donate_section(account) if account else "\n")


if __name__ == "__main__":
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    sys.stdout.write(with_donate(text, os.environ.get("PAYPAL_ACCOUNT", "").strip()))
