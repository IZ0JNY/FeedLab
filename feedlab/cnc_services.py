# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Ivan De Cesaris, IZ0JNY
"""Online CNC machining services suggested next to the cost estimate (links only: FeedLab sends nothing).

Every service takes a STEP file; «instant» = the price is computed online at the upload, otherwise a person sends
the quote (hours to a couple of days). List checked on 2026-12-04; the sites change: update it when a link dies.
"""
from __future__ import annotations

REGIONS = [("it", "Italia", "Italy"), ("eu", "Europa", "Europe"), ("na", "Nord America", "North America"),
           ("asia", "Asia", "Asia")]

# (name, url, city, country IT, country EN, region, instant quote, marketplace = network of many workshops)
SERVICES = [
    ("Weerg", "https://www.weerg.com/", "Gaggio di Marcon (VE)", "Italia", "Italy", "it", True, False),
    ("GC mill", "https://gcmill.com/preventivo-on-line/", "Val Brembilla (BG)", "Italia", "Italy", "it", False, False),
    ("Manufat", "https://manufat.com/preventivo-fresatura-tornitura-cnc-online/", "Lecco", "Italia", "Italy", "it", False, False),
    ("Moov3", "https://www.moov3.it/lavorazioni-cnc/", "Camisano Vicentino (VI)", "Italia", "Italy", "it", False, False),
    ("Niuo3D", "https://www.niuo3d.com/it/", "Monsampolo del Tronto (AP)", "Italia", "Italy", "it", False, False),
    ("Xometry Europe", "https://xometry.eu/en/", "Hohenbrunn (München)", "Germania", "Germany", "eu", True, True),
    ("Protolabs", "https://www.protolabs.com/it-it/servizi/lavorazione-cnc/", "Putzbrunn (München)", "Germania", "Germany", "eu", True, False),
    ("Protolabs Network", "https://www.hubs.com/cnc-machining-service", "Amsterdam", "Paesi Bassi", "Netherlands", "eu", True, True),
    ("Laserhub", "https://laserhub.com/cnc/fraesteile/", "Stuttgart", "Germania", "Germany", "eu", True, True),
    ("InstaWerk", "https://instawerk.com/", "Stuttgart", "Germania", "Germany", "eu", True, True),
    ("MakerVerse", "https://www.makerverse.com/", "Berlin", "Germania", "Germany", "eu", True, True),
    ("Facturee", "https://www.facturee.de/en/services/cnc-machining/", "Berlin", "Germania", "Germany", "eu", False, True),
    ("CNC24", "https://www.cnc24.com/milled-parts/", "", "Germania", "Germany", "eu", False, True),
    ("Craftcloud", "https://craftcloud3d.com/en/lp/cnc-machining-services", "München", "Germania", "Germany", "eu", True, True),
    ("PartQuote", "https://partquote.eu/en", "", "Paesi Bassi", "Netherlands", "eu", True, False),
    ("Parts on Demand", "https://partsondemand.nl/cnc-frezen/", "Utrecht", "Paesi Bassi", "Netherlands", "eu", False, False),
    ("Prodimode", "https://prodimode.com/cnc-machining-in-portugal-porto/", "Porto", "Portogallo", "Portugal", "eu", True, False),
    ("3DForce", "https://3dforce.com/frezowanie-cnc", "Szczecin", "Polonia", "Poland", "eu", False, False),
    ("Fractory", "https://fractory.com/", "Manchester", "Regno Unito", "United Kingdom", "eu", True, True),
    ("Get It Made", "https://get-it-made.co.uk/service/cnc-machining", "London", "Regno Unito", "United Kingdom", "eu", False, True),
    ("Xometry", "https://www.xometry.com/manufacturing/cnc-machining-service", "Maryland", "USA", "USA", "na", True, True),
    ("Protolabs", "https://www.protolabs.com/", "Maple Plain (MN)", "USA", "USA", "na", True, False),
    ("Fictiv", "https://www.fictiv.com/capabilities/cnc-machining-services", "California", "USA", "USA", "na", True, True),
    ("SendCutSend", "https://sendcutsend.com/services/cnc-machining/", "Reno (NV)", "USA", "USA", "na", True, False),
    ("eMachineShop", "https://www.emachineshop.com/cnc-machining-services/", "Mahwah (NJ)", "USA", "USA", "na", True, False),
    ("Protocase", "https://www.protocase.com/products/cnc-machining/cnc-milling", "Sydney (NS)", "Canada", "Canada", "na", False, False),
    ("PREMSA Industries", "https://premsaindustries.com/en/instant-quote", "Monterrey", "Messico", "Mexico", "na", True, False),
    ("JLCCNC", "https://jlccnc.com/", "Shenzhen", "Cina", "China", "asia", True, False),
    ("PCBWay", "https://www.pcbway.com/rapid-prototyping/CNC-machining/", "Hangzhou", "Cina", "China", "asia", True, False),
    ("RapidDirect", "https://www.rapiddirect.com/services/cnc-machining/", "Shenzhen", "Cina", "China", "asia", True, False),
    ("Star Rapid", "https://www.starrapid.com/", "Zhongshan", "Cina", "China", "asia", False, False),
    ("meviy (MISUMI)", "https://meviy.misumi-ec.com/en_gb-gb/pages/products/cnc-milling", "Tokyo", "Giappone", "Japan", "asia", True, False),
]


def by_region(region: str) -> list[tuple]:
    return [s for s in SERVICES if s[5] == region]


def line(s: tuple, lang: str = "it") -> str:
    """Markdown line: «[Name](url) — City, Country · instant quote»."""
    name, url, city, c_it, c_en, _reg, instant, market = s
    country = c_en if lang == "en" else c_it
    where = f"{city}, {country}" if city else country
    tags = [("instant quote" if lang == "en" else "preventivo istantaneo") if instant else
            ("quote by e-mail" if lang == "en" else "preventivo via e-mail")]
    if market:
        tags.append("network of workshops" if lang == "en" else "rete di officine")
    return f"[{name}]({url}) — {where} · {' · '.join(tags)}"
