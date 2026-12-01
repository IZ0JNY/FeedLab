"""«Offrimi un caffè»: PayPal donation buttons (sponsor tiers named after feed metals).

Used by the Credits window and by tools/release_notes_donate.py (which loads this file directly, so it must
import only the standard library). The PayPal account is never written in the repository: it comes from
the FEEDLAB_PAYPAL environment variable or from feedlab/paypal.txt, written by the release build from the
PAYPAL_ACCOUNT repository variable. No account = no buttons.
"""
from __future__ import annotations

import html
import os
from pathlib import Path
from urllib.parse import urlencode

# (Italian label, English label, colour, amount in EUR — never shown; None = free amount)
TIERS = [("Alluminio", "Aluminium", "#8a949c", 5),
         ("Ottone", "Brass", "#b5952f", 10),
         ("Rame", "Copper", "#b87333", 20),
         ("Argento", "Silver", "#7d8a99", 50),
         ("Oro", "Gold", "#c9a227", 100),
         ("Platino", "Platinum", "#5f6b78", None)]      # for whoever wants to give more
TEXT_IT = ("FeedLab è gratuito. Se usandolo ti piace e vuoi riconoscere all'autore qualche spiccio per le "
           "centinaia di ore di sviluppo, oltre a essertene grato ti inseriamo nei credits come sponsor. "
           "Nel messaggio PayPal scrivi il nominativo da inserire.")
TEXT_EN = ("FeedLab is free. If you enjoy using it and would like to give the author a little something for the "
           "hundreds of hours of development, we will be grateful and list you in the credits as a sponsor. "
           "Write your name and call sign in the PayPal message.")


def account() -> str:
    acc = os.environ.get("FEEDLAB_PAYPAL", "").strip()
    if not acc:
        try:
            acc = Path(__file__).with_name("paypal.txt").read_text(encoding="utf-8").strip()
        except OSError:
            acc = ""
    return acc


def url(amount: int | None, acc: str | None = None) -> str:
    acc = account() if acc is None else acc
    if not acc:
        return ""
    q = {"business": acc, "amount": amount, "currency_code": "EUR", "item_name": "FeedLab"}
    return "https://www.paypal.com/donate/?" + urlencode({k: v for k, v in q.items() if v is not None})


def buttons_html(lang: str = "it", acc: str | None = None) -> str:
    """One row of small buttons (the amounts are not shown); '' without a PayPal account."""
    acc = account() if acc is None else acc
    if not acc:
        return ""
    style = ("display:inline-block;margin:0 4px 4px 0;padding:1px 9px;border-radius:4px;color:#fff;"
             "font-size:0.8rem;line-height:1.6;text-decoration:none;white-space:nowrap;background:")
    return "".join(f'<a href="{html.escape(url(a, acc))}" target="_blank" rel="noopener" style="{style}{c}">'
                   f'☕ {html.escape(en if lang == "en" else it)}</a>' for it, en, c, a in TIERS)
