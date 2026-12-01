"""Add the «buy me a coffee» PayPal buttons (sponsor tiers) at the end of release notes.

The PayPal account comes from the PAYPAL_ACCOUNT environment variable (repository variable, Settings → Secrets
and variables → Actions → Variables); it is never written in the repository. Without it the notes are printed
unchanged. Running it again replaces the section instead of adding a second one.
Usage: python3 tools/release_notes_donate.py NOTES.md > notes.md
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import quote, urlencode

MARK = "<!-- feedlab-donate -->"
# (Italian label, English label, badge colour, amount in EUR — never shown on the page; None = free amount)
TIERS = [("Alluminio", "Aluminium", "8a949c", 5),
         ("Ottone", "Brass", "b5952f", 10),
         ("Rame", "Copper", "b87333", 20),
         ("Argento", "Silver", "7d8a99", 50),
         ("Oro", "Gold", "c9a227", 100),
         ("Platino", "Platinum", "5f6b78", None)]      # free amount, for whoever wants to give more
TEXT_IT = ("FeedLab è gratuito. Se usandolo ti piace e vuoi riconoscere all'autore qualche spiccio per le "
           "centinaia di ore di sviluppo, oltre a essertene grato ti inseriamo nei credits come sponsor. "
           "Nel messaggio PayPal scrivi il nominativo da inserire.")
TEXT_EN = ("FeedLab is free. If you enjoy using it and would like to give the author a little something for the "
           "hundreds of hours of development, we will be grateful and list you in the credits as a sponsor. "
           "Write your name and call sign in the PayPal message.")


def donate_url(amount: int | None, account: str) -> str:
    q = {"business": account, "amount": amount, "currency_code": "EUR", "item_name": "FeedLab"}
    return "https://www.paypal.com/donate/?" + urlencode({k: v for k, v in q.items() if v is not None})


def badges(account: str) -> str:
    """One row of small bilingual buttons: «Alluminio · Aluminium», «Ottone · Brass» …"""
    out = []
    for it, en, colour, amount in TIERS:
        label = f"{it} · {en}"
        img = f"https://img.shields.io/badge/{quote(label, safe='')}-{colour}?logo=paypal&logoColor=white"
        out.append(f"[![Sponsor {label}]({img})]({donate_url(amount, account)})")
    return " ".join(out)


def donate_section(account: str) -> str:
    return (f"{MARK}\n---\n\n### ☕ Offrimi un caffè / Buy me a coffee\n\n"
            f"{TEXT_IT}  \n*{TEXT_EN}*\n\n{badges(account)}\n")


def with_donate(notes: str, account: str) -> str:
    notes = notes.split(MARK)[0].rstrip()
    return notes + ("\n\n" + donate_section(account) if account else "\n")


if __name__ == "__main__":
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    sys.stdout.write(with_donate(text, os.environ.get("PAYPAL_ACCOUNT", "").strip()))
