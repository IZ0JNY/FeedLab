"""«Sostieni FeedLab»: PayPal donation box and buttons (free amount + sponsor tiers named after feed metals).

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
TEXT_IT = ("FeedLab è costato centinaia di ore di sviluppo. Se lo usi e lo apprezzi, considera di sostenerne "
           "lo sviluppo e i costanti aggiornamenti con una donazione tramite PayPal (offerta libera). "
           "Tutti i donatori verranno menzionati nei crediti del software.")
TEXT_EN = ("FeedLab took hundreds of hours of development. If you use it and find it useful, please consider "
           "supporting its development and regular updates with a PayPal donation (any amount). "
           "All donors will be listed in the software credits.")
# the big button of the Credits box: PayPal page without an amount (Ivan, 1.1.0)
FREE_IT = "Dona con PayPal (offerta libera)"
FREE_EN = "Donate with PayPal (any amount)"
TITLE_IT = "Sostieni FeedLab"
TITLE_EN = "Support FeedLab"
TIERS_IT = "Oppure scegli un livello di sponsor:"
TIERS_EN = "Or choose a sponsor level:"
SPONSORS_IT = "Elenco dei donatori nei crediti (SPONSORS.md su GitHub)"
SPONSORS_EN = "List of donors in the credits (SPONSORS.md on GitHub)"


# list of the sponsors, kept only on GitHub (Ivan, 1.0.1): updated without releasing a new version
SPONSORS_URL = "https://github.com/IZ0JNY/FeedLab/blob/main/SPONSORS.md"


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


def box_html(lang: str = "it", acc: str | None = None) -> str:
    """Highlighted Credits box: Ivan's text, a big «free amount» PayPal button, the tier buttons and the link to
    the donors (SPONSORS.md). '' without a PayPal account."""
    acc = account() if acc is None else acc
    if not acc:
        return ""
    en = lang == "en"
    e = html.escape
    big = ("display:inline-block;margin:4px 0 10px 0;padding:10px 26px;border-radius:24px;background:#0070ba;"
           "color:#fff;font-size:1.1rem;font-weight:700;text-decoration:none;box-shadow:0 2px 6px rgba(0,0,0,.25)")
    return (f'<div style="border:2px solid #0070ba;border-radius:10px;background:#eef6fc;padding:14px 18px;'
            f'margin:6px 0 14px 0;color:#1c2b36">'
            f'<div style="font-size:1.25rem;font-weight:700;margin-bottom:6px">💙 {e(TITLE_EN if en else TITLE_IT)}</div>'
            f'<div style="font-size:1rem;line-height:1.5;margin-bottom:8px">{e(TEXT_EN if en else TEXT_IT)}</div>'
            f'<a href="{e(url(None, acc))}" target="_blank" rel="noopener" style="{big}">'
            f'💳 {e(FREE_EN if en else FREE_IT)}</a>'
            f'<div style="font-size:0.85rem;margin:2px 0 4px 0">{e(TIERS_EN if en else TIERS_IT)}</div>'
            f'<div>{buttons_html(lang, acc)}</div>'
            f'<div style="margin-top:6px">🏅 <a href="{e(SPONSORS_URL)}" target="_blank" rel="noopener">'
            f'{e(SPONSORS_EN if en else SPONSORS_IT)}</a></div></div>')
