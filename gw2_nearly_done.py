#!/usr/bin/env python3
"""
Le Finisseur - Guild Wars 2
Liste les succes (tous types) presque termines pour les prioriser.
Lecture seule. Python 3.8+, aucune dependance.
Permissions de cle requises : account + progression.
"""
import argparse, csv, datetime, html, json, math, os, pathlib, re, sys, time
import urllib.error, urllib.parse, urllib.request, webbrowser

__version__ = "1.0.0"

try:  # consoles Windows : ne jamais planter sur un caractère exotique
    sys.stdout.reconfigure(errors="replace")
except (AttributeError, ValueError):
    pass

LANG = "fr"
STORE = None
STATIC_TTL_DAYS = 14
WIKI = {"fr": "https://wiki-fr.guildwars2.com/wiki/", "en": "https://wiki.guildwars2.com/wiki/"}
CACHE_VERSION = 3  # incrémenter quand le contenu mis en cache change


def say(fr, en=None):
    print(en if (LANG == "en" and en) else fr)


def app_dir():
    """Dossier du script, ou de l'exécutable PyInstaller (jamais le dossier temporaire)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))

BASE = "https://api.guildwars2.com"
RESET_FLAGS = {"Daily", "Weekly", "Monthly"}
# Contenu indisponible ou temporaire : « Historique », saisons JcJ d'héritage, événements bonus.
HISTORICAL = {"historique", "historical", "history", "saisons jcj d'héritage", "legacy pvp seasons",
              "événements bonus", "evenements bonus", "bonus events"}


def is_historical(name):
    return (name or "").replace("\u2019", "'").strip().lower() in HISTORICAL

TXT = {
    "fr": {
        "title": "Le Finisseur", "hastitle": "Donne un titre", "colsl": "Colonnes", "auto": "Auto", "lvl": "Niveau requis", "tpl": "Comptoir :", "w2t": "Ouvrir sur le wiki anglais", "rar": {"Junk": "Camelote", "Basic": "Basique", "Fine": "Raffiné", "Masterwork": "Chef-d'œuvre", "Rare": "Rare", "Exotic": "Exotique", "Ascended": "Élevé", "Legendary": "Légendaire"}, "typ": {"Armor": "Armure", "Back": "Objet de dos", "Bag": "Sac", "Consumable": "Consommable", "Container": "Conteneur", "CraftingMaterial": "Matériau d'artisanat", "Gathering": "Outil de récolte", "Gizmo": "Gadget", "JadeTechModule": "Module de technologie de jade", "Key": "Clé", "MiniPet": "Miniature", "PowerCore": "Noyau d'énergie", "Relic": "Relique", "Service": "Services", "Tool": "Outil", "Trinket": "Bijou", "Trophy": "Trophée", "UpgradeComponent": "Composant d'amélioration", "Weapon": "Arme"}, "u": ["or", "argent", "cuivre"], "yes": "oui", "exp": "Exporter en CSV", "tab_all": "Tous", "wsum": "Pondération du score", "w_prog": "Progression", "w_low": "Peu à faire", "w_ap": "AP restants", "w_rew": "Récompenses", "w_cost": "Faible coût", "wreset": "Réinitialiser",
        "lmc": "Coût max (or)", "costlbl": "Coût pour finir", "unk": "non chiffré(s)", "costtip": "Prix d'achat immédiat au Comptoir (objets échangeables uniquement)",
        "fav": "Épingler", "hide": "Masquer", "unhide": "Réafficher", "fvonly": "Favoris seulement", "showhid": "Afficher les masqués", "hidn": "masqués", "s_cost": "Coût croissant", "sub": "Succès en cours, classés par proximité de la fin",
        "search": "Rechercher…", "all": "Toutes les sous-catégories", "minp": "Progression min.",
        "rep": "Afficher les répétables", "repchip": "Répétable", "reward": "Avec récompense", "m_pve": "JcE", "m_pvp": "JcJ", "m_wvw": "McM", "m_hom": "Panthéon", "hom2": "GW2 → GW3 · Monuments : Guild Wars 2", "hom1": "GW1 → GW2 · Monuments : Guild Wars", "hom_note": "Ces succès du Panthéon des Hauts Faits relient Guild Wars 2 et Guild Wars 3. Certains sont rétroactifs, d'autres comptent à partir du 8 décembre 2026. Si une progression semble bloquée, connectez-vous avec un personnage concerné ou passez par l'Arche du Lion ou l'Œil du Nord pour la rafraîchir.", "hom1_note": "Ces succès du Panthéon d'origine relient Guild Wars à Guild Wars 2 : leur progression vient de votre compte Guild Wars.", "hascost": "Avec coût estimé", "costinfo": "Coûts : {c} collection(s) chiffrée(s) sur {n} (sans prix : {u} · trop longues : {b}) · éléments manquants : {t}", "nocost": "Coûts désactivés (--no-prices)", "sort": "Tri",
        "s_score": "Priorité", "s_pct": "% fait", "s_rem": "Reste (petit d'abord)", "s_pts": "AP restants",
        "tier": "Prochain palier", "pts": "pts", "left": "Reste", "missing": "Manquants",
        "more": "et {n} autres", "count": "succès affichés", "pl": "restants au total", "aptitle": "Points de succès (AP)", "tot": "Total restant :", "mastery": "Points de maîtrise", "allg": "Toutes les catégories",
        "showmore": "Afficher la suite", "none": "Aucun succès ne correspond.",
        "expl": "Priorité (0-100) : moyenne pondérée de la progression, du peu qu'il reste à faire, des AP restants, des récompenses (objet, titre, maîtrise) et du faible coût. Poids réglables en haut de page et mémorisés.",
        "gen": "Généré le", "wiki": "https://wiki-fr.guildwars2.com/wiki/",
        "r_item": "Objet", "r_title": "Titre", "r_mastery": "Maîtrise", "r_coins": "Pièces",
        "csv": ["ID", "Nom", "Catégorie", "Actuel", "Max", "% fait", "Reste", "Points restants", "Priorité", "Récompenses", "Répétable", "Coût (or)", "Mode"],
    },
    "en": {
        "title": "The Finisher", "hastitle": "Grants a title", "colsl": "Columns", "auto": "Auto", "lvl": "Required level", "tpl": "Trading Post:", "w2t": "Open on the French wiki", "rar": {"Junk": "Junk", "Basic": "Basic", "Fine": "Fine", "Masterwork": "Masterwork", "Rare": "Rare", "Exotic": "Exotic", "Ascended": "Ascended", "Legendary": "Legendary"}, "typ": {"Armor": "Armor", "Back": "Back Item", "Bag": "Bag", "Consumable": "Consumable", "Container": "Container", "CraftingMaterial": "Crafting Material", "Gathering": "Gathering Tool", "Gizmo": "Gizmo", "JadeTechModule": "Jade Tech Module", "Key": "Key", "MiniPet": "Miniature", "PowerCore": "Power Core", "Relic": "Relic", "Service": "Service", "Tool": "Tool", "Trinket": "Trinket", "Trophy": "Trophy", "UpgradeComponent": "Upgrade Component", "Weapon": "Weapon"}, "u": ["gold", "silver", "copper"], "yes": "yes", "exp": "Export CSV", "tab_all": "All", "wsum": "Score weighting", "w_prog": "Progress", "w_low": "Little left", "w_ap": "AP left", "w_rew": "Rewards", "w_cost": "Low cost", "wreset": "Reset",
        "lmc": "Max cost (gold)", "costlbl": "Cost to finish", "unk": "unpriced", "costtip": "Instant-buy price on the Trading Post (tradable items only)",
        "fav": "Pin", "hide": "Hide", "unhide": "Unhide", "fvonly": "Pinned only", "showhid": "Show hidden", "hidn": "hidden", "s_cost": "Cost (lowest first)", "sub": "In-progress achievements, ranked by how close they are to done",
        "search": "Search…", "all": "All subcategories", "minp": "Min. progress",
        "rep": "Show repeatables", "repchip": "Repeatable", "reward": "With reward", "m_pve": "PvE", "m_pvp": "PvP", "m_wvw": "WvW", "m_hom": "Hall of Monuments", "hom2": "GW2 → GW3 · Monuments: Guild Wars 2", "hom1": "GW1 → GW2 · Monuments: Guild Wars", "hom_note": "These Hall of Monuments achievements link Guild Wars 2 and Guild Wars 3. Some are retroactive, others count from December 8, 2026. If progress seems stuck, log in with a relevant character or visit Lion's Arch or the Eye of the North to refresh it.", "hom1_note": "These achievements from the original Hall of Monuments link Guild Wars to Guild Wars 2: their progress comes from your Guild Wars account.", "hascost": "With estimated cost", "costinfo": "Costs: {c} collection(s) priced out of {n} (no price: {u} · too long: {b}) · missing elements: {t}", "nocost": "Costs disabled (--no-prices)", "sort": "Sort",
        "s_score": "Priority", "s_pct": "% done", "s_rem": "Remaining (smallest first)", "s_pts": "AP left",
        "tier": "Next tier", "pts": "pts", "left": "Left", "missing": "Missing",
        "more": "and {n} more", "count": "achievements shown", "pl": "remaining in total", "aptitle": "Achievement Points (AP)", "tot": "Total left:", "mastery": "Mastery points", "allg": "All categories",
        "showmore": "Show more", "none": "No achievement matches.",
        "expl": "Priority (0-100): weighted average of progress, little left to do, AP left, rewards (item, title, mastery) and low cost. Weights are adjustable at the top and remembered.",
        "gen": "Generated on", "wiki": "https://wiki.guildwars2.com/wiki/",
        "r_item": "Item", "r_title": "Title", "r_mastery": "Mastery", "r_coins": "Coins",
        "csv": ["ID", "Name", "Category", "Current", "Max", "% done", "Remaining", "Points left", "Priority", "Rewards", "Repeatable", "Cost (gold)", "Mode"],
    },
}


# Icône officielle des points de succès (PNG 45x45, intégrée en base64)
AP_ICON = (
    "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"
)


# Panthéon des Hauts Faits : seules les catégories « Monuments : Guild Wars » (GW1 -> GW2) et
# « Monuments : Guild Wars 2 » (GW2 -> GW3) en font partie. Les objectifs du Panthéon (Fondamentaux, JcJ, McM)
# restent classés JcE / JcJ / McM, comme les succès normaux.
HOM_CAT_RE = re.compile(r"^\s*monuments?\s*:\s*guild\s*wars", re.I)
HOM_GROUP_KW = ("panthéon", "pantheon", "hall of monuments", "hauts faits")


def is_hom_cat(cat, extra=()):
    return cat.strip().lower() in extra or bool(HOM_CAT_RE.match(cat))


def hom_sub(cat):
    """gw1 = Guild Wars -> GW2 (Panthéon d'origine) ; gw2 = Guild Wars 2 -> GW3."""
    return "gw1" if re.search(r"guild\s*wars\s*$", cat.strip(), re.I) else "gw2"
# JcJ / McM = succès des catégories du jeu portant ce nom (catégorie OU sous-catégorie, FR/EN) ; tout le reste = JcE.
PVP_NAMES = {"joueurcontrejoueur", "playervsplayer", "pvp", "jcj"}
WVW_NAMES = {"mondecontremonde", "worldvsworld", "wvw", "mcm"}


def _norm(t):
    return re.sub(r"[^a-z]", "", (t or "").lower())


def mode_of(cat, grp, flags=(), extra_wvw=(), extra_pvp=(), extra_hom=()):
    """pve (JcE) / pvp (JcJ) / wvw (McM) / hom (Panthéon), d'après les catégories du jeu.
    Le drapeau « Pvp » de l'API n'est volontairement pas utilisé : il mélange des succès."""
    if is_hom_cat(cat, extra_hom):
        return "hom"
    names = (cat, grp)
    if any(n.strip().lower() in extra_wvw for n in names) or any(_norm(n) in WVW_NAMES for n in names):
        return "wvw"
    if any(n.strip().lower() in extra_pvp for n in names) or any(_norm(n) in PVP_NAMES for n in names):
        return "pvp"
    return "pve"


# Couronne officielle des titres (PNG transparent, intégrée en base64)
TITLE_ICON = (
    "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"
)


# Icônes officielles des points de maîtrise par région (PNG transparents, intégrés en base64)
MASTERY_ICONS = {
    "tyria": (
        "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"
    ),
    "maguuma": (
        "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"
        "vtQ11P8CCeSOaqo9iJ8AAAAASUVORK5CYII="
    ),
    "desert": (
        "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"
    ),
    "tundra": (
        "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"
    ),
    "jade": (
        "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"
    ),
    "sky": (
        "iVBORw0KGgoAAAANSUhEUgAAACwAAAAuCAYAAABTTPsKAAAMo0lEQVR42u2Za2wc93XFf/PY2d3Z9y53uXyKlERyJcqmbDl+SDb9"
        "UPx26pRNDNcO0sApUlcNAkioC7goajdF27RNKcAFDARtXAFtYxtIbNdOqsqx5diyLVnWm6S4JMWHuOSSS3IfXO7M7uzuzPRD4yBA"
        "/ZBqudEHn6/zn/89c3Fx7rl34HN8js8ef/nuu/bD3/tr+7O4W/wsLs1MjFPPzXNZEx7YvVvdtW9fFOD8qVPo6VmePHToW7v27YsO"
        "DA76LzvC8b4+T7i1NbFr375odSVNfnyYeqXyg2BTU3tPV1fzZUc4EIlEJEmKBJua2tfHFHxWjnIui0OWw4rXm7hUWb5khAVF8Yiy"
        "3OZQlGNydoKecBktNY7sdj8iynJbR2dn+LIhPLB7t+p0OjeKghBemZ1lcnicah0KE2cRBOF2URT7VJ+v7bIhHO/r8yDLnUhSv7qW"
        "4tomg4hfoHT+LFVdjwiCkHDIcvNlQzgQiUREQdho1+u3LQ+fwKdI6DXw2DkyU1MgCAkkKTawe7f6Gyc8MDjod/l8fYIobivl83hX"
        "x1go2mSK0OIqspg8i2WaEUEUE4m77tr0aePJn6ZuO/r7Yz6/v0uU5YQAXavjI1zbLfLOsou6LbChyc35TJJSLoc/Gt2uqOrpx195"
        "RRubmEi/sGdP8f+F8J/u32+nRkZYf9VVd4iKkpBE8VZBFO+o6LrHkT0LaCyumCwUqty61UOwPEVhYQFvKLRVlqSvi6HQxkRv7/NP"
        "HDx4bPzwYRL9/d954qab/vEzI6y43Uy9tR+xuvrq+htvRxBFrVoue5YmJ2lxp6jYHkbn0sznqizmTCIemeToMKHmZpyqukNR1bC+"
        "knls5tUXsKIbsOr11MXEly7m8J4XX+ygXv9BwGN92zv1E5bnZ1nVZAVRQpsbxsqOcWykyPh0Eb1cRzDruP0RFpZ0vK2dGJpG8dxI"
        "1Dn6GkKtTM9XHqFWrX4/evXV2uiBA8Ylz7BLVSMAwQ1XENH/k8bIOCv6HIdfDxH1aqxmNaYnVymu1QFIpmo4g2vEWltIvf4ybR3N"
        "9HX4KXgkklkvnU7nc6Io9sXD4dlLrhK79u2LOp3OjW6v9w8N08HcioSzmkfVF/nKVo0mq8DcyDLnJzSwJBAUVsoOcjpgVLht6zpU"
        "t5vkosFPD51Dbe9GFMUHBUlKBJua2i9pSex58cWOUCzWKyrKjZIsf7tcLOIrDdHdUOCZZ9eYGM0xfGIR0xbY2ufhy18Mccs2H26n"
        "SLYokZ5fITk6xen3jyKrXiRJwt+xkUC8GVlRwqIkZW4YGCjG4nF99MiR2qcqiYHBQb/P7+8Snc5tkiQ9VtV1ymtrxGplfHWRarlK"
        "arnMt39f5fY7grhVHVm2kSyJmVkZQ9jESFLlmX8aY3x+luDQMG2tMUy9REXTEGV5kyjL210+31JHf39loK0t93GS94kZHj1wwNj+"
        "1a8qTq/3CUPT4tm5OfITp2nOJXnzUIbpTIUn/yTAwL01fA15FHcRR0jH9lj4wxV8LoEGd5D1Le0okpdTQxO0xgKITgXNlHG4XKh+"
        "f6cFR8ZGRo6QStU/LsvCRz144o03vjx/duTF7PQYlqEhmDW8isA17TLrPAaH3hnjF784w589FGPLdoOuHhPTqIDfRozI2JKKadho"
        "y61Mn2knPQsrWR//9rPDTCxk6NvSgTPQgBRvJ7Oq4/Z7sGxwhWIkdvTzvfvuEy6qJIZOnjx49Q03IJurOKbeYNt6G0EQMDWLpVWT"
        "nx9d5tEvRblms0kwVMFUQgiqghC5F5ikpp3BFiIgx3G5BFbGZ3GaHjYqKpMlB+Mzq6xvd3BFdJrusIApi4xXIjRtuR13MPj4Rdfw"
        "C3v2FBkcDFzRd/112UDrq0NDz7E+sMZYMsuP948TC3noW+9HEEEJeBBcCigRBFnGrmqAH4Ea1PMszXjQihWKFRGXBJ2tId6emie9"
        "sMLakhPV76Hxpvvovf8BqkbtmtNHj078n2QtHg47BUXpbOru1uQvPMSJs1Wu7/aSWOenM1Il5jMRALMqUsvXsfQSteJL1MpZyqUN"
        "5EYdzJ41OHk0TU4vc3y6wNC0zPySgGWJKEqQ84sVxK4badv520gO5w8dshz+VDosgBPAFWul3PVFjp9ZolqDgFuirFUprtZYWxGh"
        "LmIsF8kdK1DO6BgFP9pKM5VKAw2dHgJtKkXDJr8WIld0UrfqmKaLYHcf3Xffj+xwIAhCAlH0fJxKXFjjEARPtVxGDQbobPEgApYB"
        "YxNVdN1mcdqkuGRTmLXInKoz+195Msdmkb1R0ueLVComuZyBUXFhI4D4P2EVh4LqDyAIArZtYwuC8YETvOgaHhgc9Efb2raKothn"
        "WRalbJbKyGs0xhWKazVOTFeI2Qq25KC1s4GZpMzUmEEu7cKqi3jDDTTOd3P68CwVZw414MOpxsiJsGpXEQXwum2C9QWmjx3lijvu"
        "QoA+QZZj8b4+D6BfsA4PDA76E729XQ6X6ypRku7V8/n49M+f456uMqeHljg1XkCp28RcApJDIJ21mFsw0IsVTMNGdDSiuLtZzWaY"
        "Tw+zki0xP1UiVYxRsUT0+ho1K0/I5+ee/jjLM1Pkqk6i69apkixrbq+32Hvrrdn3X3pJvyDCdz/6aJPH57tBkKQr9Xz+S4uHXiah"
        "zLCUzvHTw8uMp3WwIBxQCIRdWLU6ZrWKW/FQI4o7uI6a6aC4usRiscKKHqQuhlguhamZBuVaBsMsUq2b+J02t93Qw/D7w2goNHZ2"
        "dgqiWJWdzokPc3HSh00SzVu2JCSHo92qVv98+tX/4P4rZZy2wWqxyrb+zdx552am5/KUK1U6W4PEfRbGWgWjJiOoreTzK0zOzoHo"
        "QBOiWGorRUNhIWewrM9gCFk2bOrmjntu5pbrN7O0kMcqa0yeOoPp9CjRzs6GmmE87/V6Ofz884WPJbzpgQfc8Xi8o6ppPyq++TI3"
        "dbhZy2fR1/I4nE7OjBUwRYnNjQ7eOz5PtW7S7BWpVmwcbg962SS3NEeppuBwuiloFuOzObKFAjkji1Zb4sprNtPYFMfn99AcdDA9"
        "eZ6x5AxbuptYGj1LvmwGWnt7e/Pp9L+2dXby6636f7W/v3jzzUdSJ47/sHLsCO1Sgfm6yKol4A+q1BU/BcFHpVSiMfU62azGubky"
        "iYYgDX4XqgfqpoEkO8hYLeh6nZXlIlq1hoVFqa4Rao2R2LqJNUPCF2/BymZYTmdQHBLmWg3yReqKgKu1hRt37eK7O3cKH+klvvv2"
        "2383dODAY9mzQ2y69gs4m1uR/UG84TAIApVSiXq1ymLyLPHhH9ERqPPPP0uTmitjmjZdbT6aok4sRAq1BrS1KtlcHqNewbJNagps"
        "vK4PVXGg42H7Q19DcbtR/X4cLhflYhFteQWrVGLy3Xeo2jaJO+/kqYcfFj5U1mzTTPbu3Im0c+fv1U1zAUCU5TYEISFI0jZPIHBd"
        "RdM8/pCHKxMq2XSe23Y00hjvYGgqT3IsTTpfojEWQjIMCpkFVLeLa6+9nmBTC3W7wsTICE6fguVTUNxu3F4vsqK8Y5lm0qGq5/zN"
        "TclatZq6rqe7V1CUb9UMY8cnurWB3bvVeF+fJxCJRCS3OyoJgktUlIQoSdtFUXxw6d0f0+94jSPv5ZAdMue0BkLNLXTGw7SFw0xN"
        "pjjz3gQPfv23SM3rTC6WyczNEnYpNIRCnD8/zoINV/3BdwjE4wdt0zxu1mrvmqaZtUxTr+h6dmZ6+kN98Yc2jhf27tV/KdzLQHJg"
        "9241cdddOUVVDSwrmZ0YeXL/wiLprBv35h04uzejtLRwbmme0vQot2zrIuj2UMgXOT2fRd22g0DPRsxslkw6TU1UWJ45z2omg6+h"
        "4SWrXk8NnTx58EJ2FRc0hL6wd6/O3r3HH3/lFU0NBkfnJyto1R62Pvy7xLu6EGUZs1bDGw6TenueYmqY9oiPf3/rBNG7v0aopRVJ"
        "lpEVhcrqKmtvvcfsW0k2zKRo7ulJrRUKpy50sXJRY/7bzz670rtjx5P5+UV2/vFjBJqbn5YcjklRlpdkRak4VVV1BKLK7KmTmNoq"
        "y83X0HHdDhSXS5Nk+X1BFJMOt3uysWfjGXfEvymdPEui/yaS+/c/+0mz3CdOHB+Fvzp82Abq2cXFLtXna7NMUxclSXU4HF22KMoC"
        "OGd+8i9PlWfGiD3wR0Ta2x8HsGq1pGma2V9lShBctVrtVafb/c0nbr75mQveQ3+a3dova/1X/iMeDjuf/sY3lr/5t39ju1eXiN3z"
        "O39fWF5+2inLrrGDB2c/OP+BG/v193+zv73eetPe9dQ/2B98yKVYs36Oz/ER+G/5jat3EdBHkQAAAABJRU5ErkJggg=="
    ),
    "wild": (
        "iVBORw0KGgoAAAANSUhEUgAAACwAAAAuCAYAAABTTPsKAAAMu0lEQVR42u2Za2xcZXrHf+97zpy5ezwzvsw4HsdOYjyxAw4kUYgT"
        "EhIuG2AjtN5utVroLrAqbekWKUh0l6paaKnUy66ShUpIW4lVPlSl7LawKqUhsCTQJE7iSxLiJB47tuN47Pg2Mx7PzBnP7ZzTDy0V"
        "aoFNFtDmA/+v57zv8z+P/s/1wJf4El88nj9xwvrW3/7Y+iLull/EpYnxcbKpDDc04e69e11PHDhQCxAfHmc+afDc0aOPP3HgQG33"
        "vn1VNxzhUGenO9DYGH3iwIHazGKeieF5KoXCT6vD4aa21taGG46wLxgMKooSrA6HmwL1zWSLGrlkEpuqBjSPJ/p5eflzIyw0zS1V"
        "NWLTtP7pqxWE8HJ1IoHqdD4mVTXS3NISuGEId+/d67Lb7WukEIHE5CTjp08hnQGmx+cRQtwjpex0eb2RG4ZwqLPTjaq2oCjb01kF"
        "EViLKKSYjo1TyueDQoioTVUbbhjCvmAwKIVYY1Uqu67EplGrGzGzV8mXNObGJ0CIKIpS1713r+u3Trh7374qh9fbKaTckFtMMzk0"
        "TGrwEJZZwbA8xC8OYxpGUEgZje7evfaz2lM+i27v+/73V0RWrrxF0bRbpZR7LvUNa0tmHcuLCZaXJtEa2pDoRFaHcXg8NqEo01u6"
        "u/W6TZtKQ4cOFX8Tu+r1Hvizgwet+MWLrFq//l6paVFFyp1CynsL+bw7lalgYqOcy2IUdTR/PZl8mfTMDB6/f72qKN+Wfv+aaEfH"
        "q88eOdI/0tNDdPv2J5+9446//8IIa04nw/0jSGf926vWNSGk1EvLy+75sXEWtQYyy1fIxPrAnCafzaHaV3Dl3Aj+hgbsLtdWzeUK"
        "ZJLppy8eOY27GsxKJf6FSeKp119vplL5qam4vjc5VWZm+CxGfkmTisLURILLkxZT//kaVm4KjCyldA7TFJT0ZRqaqynqOsnLU7WJ"
        "0SIVQ2HTg9spl0o/rr3tNv1aJXJdQedwuYJC09wNzbXMDw+QykhmirX0vXuKiZEEiZ6fw/IilBMAWOlLlJLDLM1lGDjYw+KlBD41"
        "QnomTnphENVu/2e7w9EZCgTsn3uWeOLAgVq73b7G6fH8kSItHPUNpFjJ+EiGUHQ9jS01WNk4tnISwf90luUUtR4gu8DWO+5CTyoc"
        "e/M9hvr7CK9eiZTym0JRotXhcNPnKomnXn+92V9X1yE1bZuiqt9bzmSYToLzlrsZ+8UBsmMniQ8OYFlQ3X47TXc9TOPaXQibm2J6"
        "AasM53r6OHf8XeobW/H5a6mOeAiuCKNqWkAqytyW7u5MXSiUHzp5svyZgq57374qb1VVq7TbNyiK8nQpn2c5m0Uul7DioxjpOPFC"
        "gDX338emLXdTFV6FROJMl0jEdxOQGZRsgkOvvE5qJsb5/rdpbO+iruCjoOtIVV0rVbXL4fXON2/fXuiORFKvPfVU5jf28NChQ8Wu"
        "b3xDs3s8zxZ1PZScmmIqFqO4qLDQe5j8/BAtf/zXuDd04av245WCoJtCvaGd8td5m5x2D7IAnuoQajDM3NhppCeAtEnsagmbw4Gr"
        "qqrFhJPDFy6cJB6vfJqXxSc9+PMjR3bPjowfTM+m0PVlyss6DpePxtY1qEh6/+Mdxs8Msub+J5Dbuqi+qZ7FUZ0mh42dq6u3ehf5"
        "nSnd7FguLGwX+ZzjXM8plgyLoeP/wsxIL8Gb7yJQG6CtxU2hrINdw+EP4vI4aO5o5W8eeEBclyQunjnTs2FLF+ezZ0lclZjBTlRp"
        "kR+eJDtzhbET71C3/XHEinbCpo1VSyVKThuPbfQNFUs8/+Zsrsu0WY6VRv2Ll7ILTybmM9jdVWi2WoSpkp44jxQbuaJa2DSNwIoI"
        "lXKJxrY1OH2+Z65bEkOHDhWrO9r3t69vP+L3Gb83GRulhB19+hLn/vVlhKOaus1fwxW5mbaQEw/q+WDFcXhNg9KWXRKJUlL7WVna"
        "yjkrv2u4f8A7emEEKQ1yiwtgd5OfPUtu5hyLmQzpxXma1obYtHsLUrLxwtmzhz4pL39q0IUCAbvQtJaGm1r1bXaP+/Crxwl3biE5"
        "OkzZcuOu60Bkc+hzdhxudZ23XL70q8N6T6QuEA8LPfDB+Ph901euMnBsAKNcIDU6SD6XolxI/7dxRxi5rHPL3V1svHcrmt3+csWy"
        "Ap8pSwiwAwTq/bR1BDjf18tyegm7z49++RKaplGshAm0NlVKVv5rI4PDFDa3sqpS+MfS3DStzfUsrF9PbnGBWN8ERqWClUuBWUQR"
        "dlbe1MDG+3ag2mwIIaJI6f60LHFthUMId2l5GZffS3XbJlRvNaV8jvTYIMVCiTPDVxi4MKpOxq+SGJnggzdP8PbZkYcDdgeDvf0s"
        "zE4xdXmM8tIMGEWk5gYsEODw+hBCYFkWlhDFDzvB6ybcvW9fVW0ksl5K2WmaJrlkkjNnhkmZKqn4RTJjJ1GSU2iJafwelfjcDCfe"
        "/jdS8V7So73I2BCRmRTT/b3Mzs6geANUe32oFR1NMRBSYhop4lMTXOo/g2kYCOgUqloX6ux0X1fQde/bVxXt6Gi1ORy3SkV5IL+4"
        "GDrxfi+ivYvp996gOB9HFEu4PWHKxTyJxRlyqTmsTJIqWcGmCqQQDE1f5kIigZ5JU1iaQxQWUaRAWBVK+TmkzUlo02aWUhmUco7a"
        "lStdiqrqTo8n07FzZ7Lvl7/MX5OHm1taAnaHo1NIGdVTqfU9bx1FdzcyfbiPdM9bmNk0plmgnJ/F4/XiNlQqiTSa5qKEE1N4yCyb"
        "pPIFMIq4Kzq1NonDFFRJDxgFkBZmucDEkQGit+9gduwKsWPHkELsUTXtq9XhcNPHrQaUj5skGtatiyo2W5NZKv0wdqKP2q47mZtY"
        "QrPZad3zHVZ/5WEy06NY6Tnsdju1/maMikKpXAFpY3IpxfBCDMtUcCmCOreXjL6Au6JRzCcpM0dVTZA7dz3Arffdz5XTF9BzKuPn"
        "L6FphlbX0lxTLhZf9Xg8nHj11fSnezgSURUhHIVM5sWBIydpWt9FdmIOd52P8KbVTPe/y1Tvr7ipqxsTKBTzZJdzlI0iNW4PFiaZ"
        "og4IJKAX88TmL2FUShTKi6T0GH5/gFKxRCK9QFVtFXanjfkrU2juVRz5p3cY+Pe3mlxe7wuFpSX9/wbg/yt/f/H++4+NnDz18tgH"
        "M+Td9ZiLI1jZLNWRduyagV3NUNDzDJ+ew3JUoy8kcAoDd1UNAgcVQ8UywVlWkaU8lfxVKOdRFMHC8jQ1NSE8wVWUA2kaozeRzxro"
        "qSSW4mDh6lVSiSI+IWhob+Arf/IIz9+1S3wi4b88duzvBo8cfzp+bojWzVuoagjgdmt4AgEQgkIuR6VUYjoWo++dAQxXmHhPL6KY"
        "olJIIj1RIi0dSMtATWURlTKV/Az53BwmJrpapCkSJVM0CLb72PGdh9CcTlxVVdgcDpYzORYXUhQWdSb7LyGUAtFdG3jxoYfExxYO"
        "yzBi67ZvYe3W2/dYhqlLaapSVSMIERWKssHt820u6LrbWxOi7XcfZfDtfuq27KG9YzXx84dJTc+iWaMUiwaokL46SHXAz84HdlCu"
        "eChUDM5+8B55W4gAfjSnE6fHg6ppx03DiNlcjtGahtpYucYXb2iPRjW7eKxSWt71a7u17r17XaHOTrcvGAwqTmetIoRDalpUKkqX"
        "lPKbp4+eZFrcwuVj53BUexCT7xJa1UxdnZ/OjpWcO3Gcy6dP84c/+CEjp88wOzlJf28Paxs3E6qJcPDYQbT6Krp/8Pv4QqHDlmEM"
        "GOVyj2EYSdMw8oV8Pjlx+fLH9sXiWncQ0d2712ou1wZFiPAvfvST59KswsjbWBVWiKx1ElixgtmxcWaHR1i/7R7mRkZRrApjE0Pc"
        "tuerlAoFlqaTlCZSJGd1hicG+foz36Wxo+NJs1KJD545c/jTSvJ1jfmv7d+fZ//+gWfeeEN3+HxD5YSF3TzHzke/RWj1CqSqYpTL"
        "eAIBEldT9Jwt4o9sY/rUz7nz6w8SbGxEUVVabtXQ02liR8/ywfl+Fq7M0dDWFs+m02evhex1j/nHXnklEd1613N6Ks+Df/oH+MLB"
        "lxSbbUyq6ryqaQW7y+Xy19dq4+dHWJydJ3pzHW23b0BzOHRFVfuElDG7yzW2oq3lnKemZu3MyGWi2zYSO3jwlV83y12XJD6KvzrR"
        "awnL1JNzM+tcXm/ENIy8VBSXzWZrtaRUBdjPvtX7YmxgiHu+vYtgU9MzAGa5HDMMI/m/hi1FNYzyYbvT/t1nd+z42TXvoT/Lbu21"
        "/fvzH+0/QoGA/aVHHll4/CcvWHOTGTZ07/xRemHhJbuqOoYPH5788P0Pi8FHz/92f3sdPW49+sI/WB9+yOexZv0SX+IT8F91GbrB"
        "CAd9OwAAAABJRU5ErkJggg=="
    ),
    "voe": (
        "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"
    ),
}
# (clé d'icône, noms de région possibles dans l'API, libellé FR, libellé EN)
MASTERY_REGIONS = [
    ("tyria", ("tyria",), "Tyrie centrale", "Central Tyria"),
    ("maguuma", ("maguuma",), "Heart of Thorns", "Heart of Thorns"),
    ("desert", ("desert",), "Path of Fire", "Path of Fire"),
    ("tundra", ("tundra",), "Épopée du Givre", "Icebrood Saga"),
    ("jade", ("jade",), "End of Dragons", "End of Dragons"),
    ("sky", ("sky",), "Secrets of the Obscure", "Secrets of the Obscure"),
    ("wild", ("wild",), "Janthir Wilds", "Janthir Wilds"),
    ("voe", ("eternity", "castora", "visions", "voe"), "Visions of Eternity", "Visions of Eternity"),
]


def mastery_info(region, lang):
    """(clé d'icône ou None, libellé) pour une région de maîtrise de l'API."""
    r = (region or "").strip().lower()
    for key, names, fr, en in MASTERY_REGIONS:
        if r and (r in names or any(n in r for n in names)):
            return key, (fr if lang == "fr" else en)
    return None, region or ""


class ApiError(Exception):
    def __init__(self, code, msg):
        super().__init__(f"HTTP {code}: {msg}")
        self.code = code


def api(path, key=None, lang=None, **params):
    q = {k: v for k, v in params.items() if v is not None}
    if lang:
        q["lang"] = lang
    url = f"{BASE}{path}" + (("?" + urllib.parse.urlencode(q, safe=",")) if q else "")
    headers = {"User-Agent": "gw2-finisseur/1.0"}
    if key:
        headers["Authorization"] = "Bearer " + key
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:200]
            if e.code in (429, 500, 502, 503, 504):
                last = ApiError(e.code, body)
                time.sleep(2 * (attempt + 1))
                continue
            raise ApiError(e.code, body)
        except (urllib.error.URLError, TimeoutError) as e:
            last = ApiError(0, str(e))
            time.sleep(2 * (attempt + 1))
    raise last


def bulk(path, ids, lang=None, key=None):
    ids = list(ids)
    out = []
    for i in range(0, len(ids), 200):
        chunk = ids[i:i + 200]
        try:
            res = api(path, key=key, lang=lang, ids=",".join(map(str, chunk)))
        except ApiError as e:
            if e.code == 404:
                continue
            raise
        out.extend(res)
    return out


KEEP = {
    "/v2/achievements": ("id", "name", "description", "requirement", "flags", "tiers", "rewards", "bits", "icon"),
    "/v2/titles": ("id", "name"), "/v2/skins": ("id", "name"),
    "/v2/minis": ("id", "name", "item_id"),
}


def trim_item(o):
    """Garde ce qu'il faut pour le nom, l'icône et l'infobulle d'un objet."""
    d = o.get("details") or {}
    lines = list(d.get("bonuses") or [])
    inf = d.get("infix_upgrade") or {}
    buff = inf.get("buff") or {}
    if buff.get("description"):
        lines += clean(buff["description"]).split("\n")
    for a in inf.get("attributes") or []:
        if a.get("attribute") and a.get("modifier"):
            lines.append(f"+{a['modifier']} {a['attribute']}")
    return {"id": o["id"], "name": o.get("name", ""), "icon": o.get("icon", ""), "rarity": o.get("rarity", ""),
            "type": o.get("type", ""), "dt": d.get("type", ""), "level": o.get("level", 0),
            "desc": clean(o.get("description")), "lines": [clean(x) for x in lines if x][:8]}


TRIM = {"/v2/items": trim_item}


class Store:
    """Cache local (14 jours, par langue) des données quasi statiques. Les prix ne sont jamais mis en cache."""

    def __init__(self, path, refresh=False):
        self.path, self.data, self.dirty = path, {}, False
        self.built = datetime.datetime.now().isoformat(timespec="seconds")
        if not refresh:
            try:
                with open(path, encoding="utf-8") as f:
                    d = json.load(f)
                age = (datetime.datetime.now() - datetime.datetime.fromisoformat(d["built"])).days
                if age <= STATIC_TTL_DAYS and d.get("v") == CACHE_VERSION and isinstance(d.get("data"), dict):
                    self.data, self.built = d["data"], d["built"]
            except (OSError, ValueError, KeyError):
                pass

    def bulk(self, path, ids, lang):
        ids = list(ids)
        tbl = self.data.setdefault(path, {})
        miss = [i for i in ids if str(i) not in tbl]
        if miss:
            keep, fn = KEEP.get(path), TRIM.get(path)
            for o in bulk(path, miss, lang):
                tbl[str(o["id"])] = fn(o) if fn else ({k: o[k] for k in keep if k in o} if keep else o)
            self.dirty = True
        return [tbl[str(i)] for i in ids if str(i) in tbl]

    def cached(self, key, fn):
        if key not in self.data:
            self.data[key] = fn()
            self.dirty = True
        return self.data[key]

    def save(self):
        if not self.dirty:
            return
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({"v": CACHE_VERSION, "built": self.built, "data": self.data}, f, ensure_ascii=False)
            self.dirty = False
        except OSError as e:
            say(f"Cache non écrit : {e}", f"Cache not written: {e}")


def sbulk(path, ids, lang):
    return STORE.bulk(path, ids, lang) if STORE else bulk(path, ids, lang)


def scached(key, fn):
    return STORE.cached(key, fn) if STORE else fn()


# Objets du Panthéon des Hauts Faits que l'API ne décrit pas encore (repli : utilisé seulement si l'API ne les renvoie pas).
# Noms, texte et page wiki relevés en jeu / sur le wiki ; icônes recadrées des pages du wiki.
SPECIAL_ITEMS = {
    110644: {"fr": "Étincelle du Panthéon : rose prismatique", "en": "Monument Spark: Prism Pink",
             "wk": "Monument_Spark:_Prism_Pink", "icon": (
        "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"
             )},
    110944: {"fr": "Étincelle du Panthéon : descendante prismatique", "en": "Monument Spark: Scion Prismatic",
             "wk": "Monument_Spark:_Scion_Prismatic", "icon": (
        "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"
        "RK5CYII="
             )},
}
SPECIAL_DESC_FR = ("Prend effet immédiatement après réception. Déverrouille une option de personnalisation "
                   "de couleur d'effet pour l'ensemble d'armes du Panthéon.")


def special_item(item_id, lang):
    sp = SPECIAL_ITEMS.get(item_id)
    if not sp:
        return None
    return {"id": item_id, "name": sp[lang], "icon": "data:image/png;base64," + sp["icon"], "rarity": "Ascended",
            "type": "Service", "dt": "", "level": 0, "desc": SPECIAL_DESC_FR if lang == "fr" else "", "lines": [],
            "wk": sp["wk"]}


def chat_code(kind, id_):
    """Code de chat [&…] d'un objet (kind 2) : 1 octet de type, 1 de quantité, id sur 4 octets."""
    import base64, struct
    return "[&" + base64.b64encode(bytes([kind, 1]) + struct.pack("<I", id_)).decode() + "]"


def item_url(item_id, name, info, lang):
    """Page wiki d'un objet : par son nom s'il est connu ; sinon recherche par code de chat, que le wiki
    redirige vers la page de l'objet (objets récents que l'API ne nomme pas encore). Wiki anglais, le plus complet."""
    if info and info.get("wk"):
        return WIKI["en"] + info["wk"]
    if info and info.get("name"):
        return WIKI[lang] + urllib.parse.quote(name.replace(" ", "_"))
    return WIKI["en"].replace("/wiki/", "/index.php?search=") + urllib.parse.quote(chat_code(2, item_id), safe="")


def req_text(d):
    """Texte d'objectif d'un succès. L'API laisse un blanc (double espace) à la place du nombre que le jeu
    insère à l'affichage (ex. « Fouiller  fois… ») : on le remplace par {n}, remplacé par le total côté rapport."""
    t = clean(d.get("requirement")) or clean(d.get("description"))
    return re.sub(r"[ \u00a0\u202f]{2,}", " {n} ", t)


def clean(t):
    return re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>", "\n", t or "")).strip()


def fmt_coins(c):
    g, r = divmod(int(c), 10000)
    s, cu = divmod(r, 100)
    return " ".join(p for p in (f"{g}g" if g else "", f"{s}s" if s else "", f"{cu}c" if cu or not (g or s) else "") if p)


def score_of(pct, rem, pts_left, has_reward):
    low = 1 - min(math.log10(rem + 1) / 3, 1)
    return round(60 * pct + 20 * low + 15 * min(pts_left, 10) / 10 + (5 if has_reward else 0), 1)


def skin_cache_path(args):
    return os.path.join(args.cache_dir, "gw2_finisseur_skins.json")


def load_skin_index(args):
    """Index apparence -> objets échangeables qui la débloquent (champ default_skin des objets).
    L'API n'a pas de recherche inverse : on parcourt une fois les objets du Comptoir, puis on met en cache."""
    cache = {}
    try:
        with open(skin_cache_path(args), encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        pass
    fresh = False
    if cache.get("skins") is not None and cache.get("built") and not args.refresh:
        try:
            fresh = (datetime.datetime.now() - datetime.datetime.fromisoformat(cache["built"])).days <= 30
        except ValueError:
            pass
    if not fresh:
        say("Construction de l'index des apparences (première fois : 1 à 3 min, ensuite en cache)…",
            "Building the skin index (first run only: 1-3 min, then cached)…")
        from concurrent.futures import ThreadPoolExecutor
        ids = api("/v2/commerce/prices")
        chunks = [ids[i:i + 200] for i in range(0, len(ids), 200)]

        def fetch(ch):
            try:
                return api("/v2/items", ids=",".join(map(str, ch)))
            except ApiError as e:
                if e.code == 404:
                    return []
                raise

        skins, done = {}, 0
        with ThreadPoolExecutor(max_workers=4) as ex:
            for res in ex.map(fetch, chunks):
                for it in res:
                    if it.get("default_skin"):
                        skins.setdefault(str(it["default_skin"]), []).append(it["id"])
                done += 1
                if done % 25 == 0 or done == len(chunks):
                    print(f"  {done}/{len(chunks)}")
        cache = {"built": datetime.datetime.now().isoformat(timespec="seconds"), "skins": skins}
        try:
            with open(skin_cache_path(args), "w", encoding="utf-8") as f:
                json.dump(cache, f)
        except OSError as e:
            say(f"Cache non écrit : {e}", f"Cache not written: {e}")
    return {int(k): v for k, v in cache["skins"].items()}


def add_costs(rows, args):
    """Coût pour finir les collections : prix d'achat immédiat au Comptoir (objets, minis, apparences via leurs objets)."""
    items, minis, skins = set(), set(), set()
    for r in rows:
        for b in r["_all"] or []:
            t, i = b.get("type"), b.get("id")
            if t == "Item" and i:
                items.add(i)
            elif t == "Minipet" and i:
                minis.add(i)
            elif t == "Skin" and i:
                skins.add(i)
    if not (items or minis or skins):
        return
    skin_items = {}
    if skins and not args.no_skin_prices:
        try:
            idx = load_skin_index(args)
            skin_items = {sk: idx[sk][:100] for sk in skins if idx.get(sk)}
        except ApiError as e:
            say(f"Index des apparences indisponible : {e}", f"Skin index unavailable: {e}")
    say(f"Prix du Comptoir : {len(items)} objets, {len(minis)} minis, {len(skin_items)}/{len(skins)} apparences liées à un objet…",
        f"Trading Post prices: {len(items)} items, {len(minis)} minis, {len(skin_items)}/{len(skins)} skins linked to an item…")
    mini_item = {m["id"]: m["item_id"] for m in sbulk("/v2/minis", sorted(minis), args.lang) if m.get("item_id")}
    ids = items | set(mini_item.values()) | {i for v in skin_items.values() for i in v}
    prices = {}
    for pr in bulk("/v2/commerce/prices", sorted(ids)):
        u = (pr.get("sells") or {}).get("unit_price", 0)
        if u:
            prices[pr["id"]] = u
    for r in rows:
        allb = r.get("_all")
        if not allb:
            continue
        priced = []
        for b in allb:
            t, i = b.get("type"), b.get("id")
            if t == "Item":
                cands = [i]
            elif t == "Minipet":
                cands = [mini_item.get(i)]
            elif t == "Skin":
                cands = skin_items.get(i, [])
            else:
                cands = []
            ps = [prices[c] for c in cands if c in prices]
            if ps:
                priced.append(min(ps))
        need = min(r["rem"], len(allb))
        priced = sorted(priced)[:need]
        r["cost"] = sum(priced) if priced else None
        r["cost_unk"] = need - len(priced)


def collect(args, key):
    L = TXT[args.lang]
    tok = api("/v2/tokeninfo", key=key)
    perms = set(tok.get("permissions", []))
    if "progression" not in perms:
        raise SystemExit("Permission 'progression' manquante sur la clé API (cochez account + progression)." if LANG == "fr" else "Missing 'progression' permission on the API key (tick account + progression).")

    acc = api("/v2/account/achievements", key=key)
    prog = {}
    for a in acc:
        cur, mx = a.get("current", 0), a.get("max", 0)
        if a.get("done") and not a.get("repeated"):
            continue
        if a.get("done") and cur >= mx:
            continue
        if mx and (cur > 0 or a.get("bits")):
            prog[a["id"]] = a
    say(f"{len(prog)} succès en cours", f"{len(prog)} achievements in progress")

    defs = {d["id"]: d for d in sbulk("/v2/achievements", prog.keys(), args.lang)}

    def load_index(force=False):
        if force and STORE:
            for lg in ("fr", "en"):
                STORE.data.pop(f"cats:{lg}", None)
                STORE.data.pop(f"groups:{lg}", None)
            STORE.dirty = True
        cats = scached(f"cats:{args.lang}", lambda: api("/v2/achievements/categories", lang=args.lang, ids="all"))
        grp_list = scached(f"groups:{args.lang}", lambda: api("/v2/achievements/groups", lang=args.lang, ids="all"))
        cat_group, grp_order, cands = {}, {}, {}
        for g in grp_list:
            grp_order[g["name"]] = g.get("order", 0)
            for cid in g.get("categories", []):
                cat_group[cid] = g["name"]
        for c in cats:
            for aid in c.get("achievements", []):
                cands.setdefault(aid, []).append((c["name"], cat_group.get(c["id"]) or "", c["id"], c.get("icon", "")))

        def pick(lst):
            # un succès peut figurer dans plusieurs catégories : le Panthéon (Monuments) gagne,
            # sinon on évite les catégories du groupe Panthéon (objectifs qui réutilisent des succès JcJ/McM/PvE)
            for t in lst:
                if is_hom_cat(t[0], args.hom_cat):
                    return t
            for t in reversed(lst):
                if not any(k in t[1].lower() for k in HOM_GROUP_KW):
                    return t
            return lst[-1]

        cat_of = {aid: pick(lst) for aid, lst in cands.items()}
        return cat_of, grp_order

    cat_of, grp_order = load_index()
    now = datetime.datetime.now()
    try:
        last = datetime.datetime.fromisoformat(STORE.data.get("cats_checked", "")) if STORE else now
    except ValueError:
        last = datetime.datetime.min
    if STORE and any(aid not in cat_of for aid in prog) and (now - last).total_seconds() > 6 * 3600:
        # un succès sans catégorie connue : le cache est peut-être périmé (nouvelles catégories après une mise à jour du jeu)
        say("Succès hors catégories connues : mise à jour de l'index des catégories…", "Achievements outside known categories: refreshing the category index…")
        cat_of, grp_order = load_index(True)
        STORE.data["cats_checked"] = now.isoformat(timespec="seconds")
        STORE.dirty = True

    # Catégories « Historique » et « Saisons JcJ d'héritage » (contenu passé, plus accessible) : repérées par nom FR ou EN
    hist_cats = set()
    if not args.include_historical:
        for lg in ("fr", "en"):
            gl = scached(f"groups:{lg}", lambda lg=lg: api("/v2/achievements/groups", lang=lg, ids="all"))
            cl = scached(f"cats:{lg}", lambda lg=lg: api("/v2/achievements/categories", lang=lg, ids="all"))
            for g in gl:
                if is_historical(g["name"]):
                    hist_cats.update(g.get("categories", []))
            for c in cl:
                if is_historical(c["name"]):
                    hist_cats.add(c["id"])
        say(f"{len(hist_cats)} catégorie(s) exclue(s) (Historique, Saisons JcJ d'héritage, Événements bonus)", f"{len(hist_cats)} categories excluded (Historical, Legacy PvP Seasons, Bonus Events)")

    skipped = nocat = 0
    rew_ids = set()
    rows, need = [], {"Item": set(), "Title": set(), "Skin": set(), "Minipet": set()}
    for aid, a in prog.items():
        d = defs.get(aid)
        if not d:
            continue
        flags = set(d.get("flags", []))
        if flags & RESET_FLAGS and not args.include_resets:
            continue
        is_rep = "Repeatable" in flags or bool(a.get("repeated"))
        if a.get("done") and not is_rep:
            continue
        tiers = sorted(d.get("tiers", []), key=lambda t: t["count"])
        cur, mx = a["current"], a["max"]
        earned = sum(t["points"] for t in tiers if t["count"] <= cur)
        total = sum(t["points"] for t in tiers)
        nxt = next((t for t in tiers if t["count"] > cur), None)
        rewards = []
        for r in d.get("rewards", []):
            t = r.get("type")
            if t == "Item":
                need["Item"].add(r["id"]); rew_ids.add(r["id"]); rewards.append(["item", r["id"], r.get("count", 1)])
            elif t == "Title":
                need["Title"].add(r["id"]); rewards.append(["title", r["id"], 0])
            elif t == "Mastery":
                rewards.append(["mastery", r.get("region", ""), 0])
            elif t == "Coins":
                rewards.append(["coins", r.get("count", 0), 0])
        missing = []
        bits = d.get("bits") or []
        if bits:
            done_idx = set(a.get("bits") or [])
            for i, b in enumerate(bits):
                if i in done_idx:
                    continue
                missing.append(b)
        miss_all = list(missing)
        more = 0
        if len(missing) > args.max_bits:
            more, missing = len(missing), []
        for b in missing:
            if b.get("type") in ("Item", "Skin", "Minipet") and b.get("id"):
                need[b["type"]].add(b["id"])
        pct = min(cur / mx, 1.0)
        rem = mx - cur
        pts_left = total - earned
        has_reward = any(r[0] in ("item", "title", "mastery") for r in rewards)
        cat, grp, cid, cicon = cat_of.get(aid, ("?", "", None, ""))
        if cid in hist_cats:
            skipped += 1
            continue
        if cid is None and not args.include_uncategorized:
            nocat += 1  # succès sans catégorie (retiré du jeu ou masqué) : sous-catégorie « ? » dans le rapport
            continue
        rows.append({
            "id": aid, "name": clean(d["name"]), "desc": req_text(d),
            "cat": cat, "grp": grp, "gord": grp_order.get(grp, 999), "icon": d.get("icon") or cicon, "cur": cur, "max": mx, "pct": round(pct * 100, 1), "rem": rem,
            "pts_left": pts_left, "pts_total": total,
            "next": {"gap": nxt["count"] - cur, "pts": nxt["points"], "count": nxt["count"]} if nxt else None,
            "rewards": rewards, "missing": missing, "more": more,
            "mode": (md := mode_of(cat, grp, flags, args.wvw_cat, args.pvp_cat, args.hom_cat)), "hsub": hom_sub(cat) if md == "hom" else "", "rep": is_rep, "repeated": a.get("repeated", 0), "cost": None, "cost_unk": 0,
            "_all": miss_all if (bits and len(miss_all) <= args.cost_max_items) else None, "_nb": len(miss_all) if bits else 0,
            "score": score_of(pct, rem, pts_left, has_reward),
        })

    if skipped:
        say(f"{skipped} succès historiques ignorés", f"{skipped} historical achievements skipped")
    if nocat:
        say(f"{nocat} succès sans catégorie ignorés", f"{nocat} achievements without a category skipped")
    say("Résolution des noms…", "Resolving names…")
    ep = {"Item": "/v2/items", "Title": "/v2/titles", "Skin": "/v2/skins", "Minipet": "/v2/minis"}
    names = {k: {} for k in ep}
    iteminfo = {}
    for k, ids in need.items():
        for r in sbulk(ep[k], sorted(ids), args.lang):
            names[k][r["id"]] = r.get("name", "")
            if k == "Item":
                iteminfo[r["id"]] = r

    # objet récompense sans nom dans cette langue (objet récent, pas encore traduit) : repli sur l'anglais, sans cache
    lost = sorted(i for i in rew_ids if i not in iteminfo)
    if lost and args.lang != "en":
        try:
            for o in bulk("/v2/items", lost, "en"):
                it = trim_item(o)
                iteminfo[o["id"]] = it
                names["Item"][o["id"]] = it["name"]
        except ApiError:
            pass
    for i in lost:
        sp = special_item(i, args.lang)
        if sp:
            iteminfo[i] = sp
            names["Item"][i] = sp["name"]
    lost = [i for i in lost if i not in iteminfo]
    if lost:
        say(f"Objets récompenses introuvables dans l'API : {', '.join('#' + str(i) for i in lost)}",
            f"Reward items not found in the API: {', '.join('#' + str(i) for i in lost)}")
    rew_prices = {}
    if rew_ids and not args.no_prices:
        try:
            for pr in bulk("/v2/commerce/prices", sorted(rew_ids)):
                u = (pr.get("sells") or {}).get("unit_price", 0)
                if u:
                    rew_prices[pr["id"]] = u
        except ApiError:
            pass
    for r in rows:
        out = []
        for kind, v, cnt in r["rewards"]:
            if kind == "item":
                it = iteminfo.get(v) or {}
                n = names["Item"].get(v) or (f"Objet #{v}" if args.lang == "fr" else f"Item #{v}")
                out.append({"k": "item", "l": f"{cnt}× {n}" if cnt and cnt > 1 else n, "n": n, "i": it.get("icon", ""),
                            "q": it.get("rarity", ""), "t": it.get("type", ""), "dt": it.get("dt", ""), "lv": it.get("level", 0),
                            "d": it.get("desc", ""), "ln": it.get("lines", []), "p": rew_prices.get(v),
                            "u": item_url(v, n, it, args.lang)})
            elif kind == "title":
                out.append({"k": "title", "l": names["Title"].get(v, f"#{v}"), "id": v})
            elif kind == "mastery":
                mk, mlabel = mastery_info(v, args.lang)
                out.append({"k": "mastery", "l": f"{L['r_mastery']}{' : ' if args.lang == 'fr' else ': '}{mlabel}".strip(" :"), "m": mk})
            else:
                out.append({"k": "coins", "l": fmt_coins(v), "v": v})
        r["rewards"] = out
        miss = []
        for b in r["missing"]:
            t = b.get("type")
            if t == "Text":
                miss.append(clean(b.get("text")))
            elif t in names:
                miss.append(names[t].get(b.get("id"), f"#{b.get('id')}"))
        r["missing"] = [m for m in miss if m]
        r["url"] = WIKI[args.lang] + urllib.parse.quote(r["name"].replace(" ", "_"))
    # lien vers l'autre wiki (nom traduit) : utile quand le wiki de la langue courante n'a pas la page
    other = "en" if args.lang == "fr" else "fr"
    st2 = Store(os.path.join(args.cache_dir, f"gw2_finisseur_cache_{other}.json"), args.refresh)
    try:
        odefs = {d["id"]: d for d in st2.bulk("/v2/achievements", [r["id"] for r in rows], other)}
    except ApiError:
        odefs = {}
    for r in rows:
        d2 = odefs.get(r["id"])
        if d2 and d2.get("name"):
            r["url2"] = WIKI[other] + urllib.parse.quote(clean(d2["name"]).replace(" ", "_"))
            r["l2"] = other.upper()
    # Panthéon d'origine (« Monuments : Guild Wars ») : chaque succès donne un titre, documenté sur la page « Title »
    # du wiki anglais (ex. Title#Chosen) ; la page du succès de même nom mène sinon à un objet homonyme.
    for r in rows:
        if r.get("hsub") == "gw2":
            link = WIKI["en"] + "Monuments:_Guild_Wars_2"
            if args.lang == "en":
                r["url"] = link
            else:
                r["url2"], r["l2"] = link, "EN"
    hom1 = [r for r in rows if r.get("hsub") == "gw1"]
    tids = sorted({y["id"] for r in hom1 for y in r["rewards"] if y["k"] == "title" and y.get("id")})
    en_titles = {}
    if tids and args.lang == "en":
        en_titles = {t: names["Title"].get(t, "") for t in tids}
    elif tids:
        try:
            en_titles = {t["id"]: t.get("name", "") for t in st2.bulk("/v2/titles", tids, "en")}
        except ApiError:
            pass
    for r in hom1:
        t = next((y for y in r["rewards"] if y["k"] == "title" and en_titles.get(y.get("id"))), None)
        if t:
            link = WIKI["en"] + "Title#" + urllib.parse.quote(en_titles[t["id"]].replace(" ", "_"))
            if args.lang == "en":
                r["url"] = link
            else:
                r["url2"], r["l2"] = link, "EN"
    st2.save()
    if not args.no_prices:
        add_costs(rows, args)
    if STORE:
        STORE.save()
    from collections import Counter
    with_bits = [r for r in rows if r.get("_nb")]
    meta = {"noprices": bool(args.no_prices), "n": len(with_bits),
            "c": sum(1 for r in with_bits if r["cost"] is not None),
            "b": sum(1 for r in with_bits if r["_all"] is None),
            "types": dict(Counter(b.get("type", "?") for r in with_bits for b in (r["_all"] or [])))}
    meta["u"] = meta["n"] - meta["c"] - meta["b"]
    args._meta = meta
    if with_bits and not args.no_prices:
        say(f"Collections : {meta['n']} · chiffrées : {meta['c']} · sans prix : {meta['u']} · trop longues (> {args.cost_max_items}) : {meta['b']}",
            f"Collections: {meta['n']} · priced: {meta['c']} · no price: {meta['u']} · too long (> {args.cost_max_items}): {meta['b']}")
        say("Éléments manquants par type : " + (", ".join(f"{k} {v}" for k, v in sorted(meta["types"].items())) or "-"),
            "Missing elements by type: " + (", ".join(f"{k} {v}" for k, v in sorted(meta["types"].items())) or "-"))
    for md, nm in (("pve", "JcE/PvE"), ("pvp", "JcJ/PvP"), ("wvw", "McM/WvW"), ("hom", "Panthéon/Hall of Monuments")):
        cs = sorted({r["cat"] for r in rows if r["mode"] == md})
        extra = (f" — {'catégories' if LANG == 'fr' else 'categories'} : {', '.join(cs[:12])}{'…' if len(cs) > 12 else ''}" if md != "pve" else "")
        print(f"{nm} : {sum(1 for r in rows if r['mode'] == md)} {'succès' if LANG == 'fr' else 'achievements'}" + extra)
    for r in rows:
        r.pop("_all", None)
        r.pop("_nb", None)
    rows.sort(key=lambda x: -x["score"])
    return rows


HTML = r"""<!doctype html><html lang="__LANG__"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>__TITLE__</title>
<style>
:root{--bg:#0f1218;--card:#181d27;--txt:#e8ecf3;--mut:#8b95a7;--acc:#e4b04a;--line:#262d3b;--g:#f0c64f;--s:#c3cad6;--c:#d58a5a;--ok:#4cc38a;--cr:#6aa7ff;--bad:#ef6b6b}
@media(prefers-color-scheme:light){:root{--bg:#f4f1ea;--card:#fff;--txt:#1b2230;--mut:#667085;--acc:#a8731a;--line:#e3ddd0;--g:#a8731a;--s:#6b7686;--c:#9a5a2f;--ok:#1f8f5f;--cr:#2f6fd0;--bad:#c0392b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.4 system-ui,Segoe UI,Roboto,sans-serif}
input[type=range],input[type=checkbox]{accent-color:var(--acc)}
header{padding:28px 20px 8px;max-width:1400px;margin:auto}
h1{margin:0;font-size:26px}h1 span{color:var(--acc)}h1 .n{color:var(--txt)}
.sub{color:var(--mut);margin-top:4px;font-size:13px}
.wrap{max-width:1400px;margin:auto;padding:0 20px 40px}
.wp{margin:14px 0 0;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:8px 12px;font-size:13px}
.wp summary{cursor:pointer;color:var(--mut)}#wbox{display:grid;gap:4px;max-width:420px;margin-top:8px}
.wrow{display:grid;grid-template-columns:110px 1fr 30px;gap:8px;align-items:center;color:var(--mut)}
.bar{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0;align-items:center}
.bar input,.bar select,.btn{background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:10px;padding:9px 12px;font:inherit}
.btn{cursor:pointer}.btn:hover{border-color:var(--acc)}
.bar input[type=search]{flex:1;min-width:180px}.bar input[type=number]{width:160px}
.chk{display:flex;align-items:center;gap:6px;color:var(--mut);font-size:13px}.chk input{padding:0}
.tabs{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px}
.tab{background:var(--card);border:1px solid var(--line);color:var(--txt);border-radius:999px;padding:7px 14px;cursor:pointer;font:inherit}
.tab.on{background:var(--acc);color:#1b1305;border-color:var(--acc);font-weight:600}.tab small{opacity:.7;margin-left:4px}.tab.sm{padding:5px 12px;font-size:13px}.tabs[hidden]{display:none}
.grid{display:grid;grid-template-columns:var(--gc,repeat(auto-fill,minmax(400px,1fr)));gap:16px}
@media(max-width:820px){.grid{grid-template-columns:1fr!important}}
.card{display:flex;gap:16px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px}
.card:hover{border-color:var(--acc)}.card.dim{opacity:.5}
.ic{width:60px;height:60px;border-radius:10px;background:var(--line);flex:none;display:grid;place-items:center;overflow:hidden}
.ic img{width:100%;height:100%;object-fit:cover}
.bd{min-width:0;flex:1}.hd{display:flex;justify-content:space-between;gap:8px;align-items:flex-start}
h3{margin:0 0 6px;font-size:16px;overflow-wrap:anywhere}h3 a{color:inherit;text-decoration:none}h3 a:hover{color:var(--acc)}
.acts{display:flex;gap:4px;flex:none}
.meta{display:flex;gap:8px;align-items:center;font-size:12.5px;color:var(--mut);flex-wrap:wrap}
.tag{padding:1px 8px;border-radius:999px;font-weight:600;font-size:11px;border:1px solid currentColor}
.tag.pve{color:var(--ok)}.tag.pvp{color:var(--bad)}.tag.wvw{color:var(--cr)}.tag.hom{color:var(--g)}.tag.rep{color:var(--acc)}.tag.sc{color:var(--acc)}
.g{color:var(--g)}.s{color:var(--s)}.c{color:var(--c)}.co{width:14px;height:14px;margin:0 7px 0 3px;vertical-align:-2px}
.apx{width:1.15em;height:1.15em;vertical-align:-.22em}.ap{white-space:nowrap}
.det{color:var(--mut);font-size:12.5px;margin-top:6px;line-height:1.5}.req{font-size:12.5px;color:var(--mut);margin-top:8px}
.pb{height:7px;background:var(--line);border-radius:99px;margin:12px 0 6px;overflow:hidden}.pb div{height:100%;background:var(--ok)}
.cp{background:transparent;border:1px solid var(--line);color:var(--mut);border-radius:8px;padding:1px 8px;font:inherit;font-size:13px;line-height:1.4;cursor:pointer}
.cp:hover{border-color:var(--acc);color:var(--txt)}.cp.on{color:var(--g);border-color:var(--g)}
button.ghost{background:transparent;border:1px solid var(--line);color:var(--mut);border-radius:8px;padding:3px 10px;font:inherit;font-size:12px;cursor:pointer;justify-self:start;margin-top:4px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.chip{display:inline-flex;align-items:center;gap:6px;font-size:12px;border:1px solid var(--line);border-radius:999px;padding:2px 10px 2px 3px}
a.chip{color:inherit;text-decoration:none}a.chip:hover{border-color:var(--acc)}
.wk{font-size:11px;font-weight:600;color:var(--mut);margin-left:8px;border:1px solid var(--line);border-radius:6px;padding:0 6px;text-decoration:none;vertical-align:2px}.wk:hover{color:var(--acc);border-color:var(--acc)}
.tip{position:fixed;z-index:100;max-width:340px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;box-shadow:0 8px 28px rgba(0,0,0,.45);pointer-events:none;font-size:13px}
.tip[hidden]{display:none}.tip .th{display:flex;gap:10px;align-items:center;margin-bottom:6px}.tip .th img{width:40px;height:40px;border-radius:6px;border:2px solid var(--line)}
.tip .tn{font-weight:700;font-size:15px}.tip .tl{white-space:pre-line}.tip .tm{color:var(--mut)}.tip .tp{margin-top:6px;padding-top:6px;border-top:1px solid var(--line);color:var(--mut)}
.crown{width:24px;height:auto;flex:none;display:block}.crown.sm{display:inline-block;width:17px;margin-left:8px;vertical-align:-1px}
.mi{width:23px;height:auto;flex:none;display:block}
.ri,.rg{width:22px;height:22px;border-radius:5px;flex:none}.ri{background:var(--line);object-fit:cover}.rg svg{width:100%;height:100%;display:block}
details.m{margin-top:6px;font-size:12px}details.m summary{cursor:pointer;color:var(--mut)}
.more{display:block;margin:20px auto;background:var(--acc);color:#1b1305;border:0;border-radius:10px;padding:10px 22px;font:inherit;font-weight:600;cursor:pointer}
.more[hidden]{display:none}
.note{color:var(--mut);font-size:13px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:-4px 0 14px}.note[hidden]{display:none}
.empty{color:var(--mut);padding:40px;text-align:center;grid-column:1/-1}
footer{color:var(--mut);font-size:12px;text-align:center;padding:20px}
</style></head><body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<symbol id="cg" viewBox="0 0 16 16"><circle cx="8" cy="8" r="7.2" fill="#e8b830" stroke="#a87a10" stroke-width="1.2"/><circle cx="8" cy="8" r="4.6" fill="none" stroke="#a87a10" stroke-width="1" opacity=".6"/><path d="M4.6 6a4.2 4.2 0 0 1 4.6-2.2" fill="none" stroke="#fff6c8" stroke-width="1.3" stroke-linecap="round" opacity=".85"/></symbol>
<symbol id="cs" viewBox="0 0 16 16"><circle cx="8" cy="8" r="7.2" fill="#c9d0da" stroke="#7c8696" stroke-width="1.2"/><circle cx="8" cy="8" r="4.6" fill="none" stroke="#7c8696" stroke-width="1" opacity=".6"/><path d="M4.6 6a4.2 4.2 0 0 1 4.6-2.2" fill="none" stroke="#ffffff" stroke-width="1.3" stroke-linecap="round" opacity=".9"/></symbol>
<symbol id="cc" viewBox="0 0 16 16"><circle cx="8" cy="8" r="7.2" fill="#cf7a45" stroke="#8a4a22" stroke-width="1.2"/><circle cx="8" cy="8" r="4.6" fill="none" stroke="#8a4a22" stroke-width="1" opacity=".6"/><path d="M4.6 6a4.2 4.2 0 0 1 4.6-2.2" fill="none" stroke="#ffd9bd" stroke-width="1.3" stroke-linecap="round" opacity=".85"/></symbol>
</defs></svg>
<header><h1><span class="n" id="t"></span> <span>· Guild Wars 2</span></h1><div class="sub" id="st"></div><div class="sub" id="meta"></div></header>
<div class="wrap">
<details class="wp"><summary id="wsum"></summary><div id="wbox"></div></details>
<div class="bar">
<input type="search" id="q"><select id="grp"></select><select id="cat"></select>
<input type="number" id="mc" min="0" step="10"><select id="so"></select><select id="cols"></select><button class="btn" id="csv"></button>
</div>
<div class="bar">
<label class="chk"><span id="lmin"></span> <input type="range" id="mp" min="0" max="99" value="50"><b id="mpv">50%</b></label>
<label class="chk"><input type="checkbox" id="rw"><span id="lrw"></span></label>
<label class="chk"><input type="checkbox" id="ms"><span id="lms"></span></label>
<label class="chk"><input type="checkbox" id="hc"><span id="lhc"></span></label>
<label class="chk"><input type="checkbox" id="rp"><span id="lrp"></span></label>
<label class="chk"><input type="checkbox" id="fv"><span id="lfv"></span></label>
<label class="chk"><input type="checkbox" id="sh"><span id="lsh"></span></label>
</div>
<div class="tabs" id="tabs"></div>
<div class="tabs" id="subtabs" hidden></div>
<div class="note" id="tabnote" hidden></div>
<div class="grid" id="list"></div>
<button class="more" id="more" hidden></button>
</div>
<footer id="ft"></footer>
<script>
const L=__L__,D=__DATA__,MODES=__MODES__,META=__META__,$=i=>document.getElementById(i);
let shown=60,tab=MODES.length===1?MODES[0]:"all",cur=null,sub=null;
const MAST=__MASTERY__,APIMG="data:image/png;base64,__APICON__",CRN="data:image/png;base64,__TITLEICON__";
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
const tag=(t,c)=>el("span","tag "+c,t);
const store={get(k,d){try{const v=localStorage.getItem(k);return v?JSON.parse(v):d}catch(e){return d}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const favs=new Set(store.get("gw2f_fav",[])),hid=new Set(store.get("gw2f_hid",[]));
function toggle(s,id,key){s.has(id)?s.delete(id):s.add(id);store.set(key,[...s])}
const W0={prog:60,low:20,ap:15,rew:5,cost:0};let W=Object.assign({},W0,store.get("gw2f_w",{}));
const STOPW=new Set(["de","du","des","d","à","au","aux","en","par","dans","sur","avec","pour","fois","et","ou","la","le","les","un","une","l","sans","contre","entre","chez","points","niveaux"]);
function plurFr(w){const l=w.toLowerCase();
 if(w.length<3||STOPW.has(l)||/[sxz]$/.test(l)||/[-\d]/.test(w))return w;
 if(/(eau|au|eu)$/.test(l))return w+"x";
 if(/al$/.test(l)&&!["bal","carnaval","festival","récital","chacal","cérémonial"].includes(l))return w.slice(0,-2)+"aux";
 return w+"s"}
function fillDesc(x){let t=x.desc||"";if(!t.includes("{n}"))return t;
 if(document.documentElement.lang==="fr"&&x.max>1)t=t.replace(/\{n\}(\s+)([\p{L}'’]+)/gu,(m,sp,w)=>"{n}"+sp+plurFr(w));
 return t.split("{n}").join(x.max.toLocaleString())}
D.forEach(x=>{x._d=fillDesc(x)});
document.title=L.title;$("t").textContent=L.title;$("q").placeholder=L.search;$("mc").placeholder=L.lmc;$("csv").textContent=L.exp;$("more").textContent=L.showmore;
$("lmin").textContent=L.minp;$("lrw").textContent=L.reward;$("lrp").textContent=L.rep;$("rp").checked=__REPDEF__;
$("lms").textContent=L.mastery;$("lhc").textContent=L.hascost;$("lfv").textContent=L.fvonly;$("lsh").textContent=L.showhid;$("wsum").textContent=L.wsum;
$("meta").textContent=META.noprices?L.nocost:(META.n?L.costinfo.replace("{c}",META.c).replace("{n}",META.n).replace("{u}",META.u).replace("{b}",META.b).replace("{t}",Object.entries(META.types).map(([k,v])=>k+" "+v).join(", ")||"-"):"");
$("ft").textContent=L.expl+" — "+L.gen+" __DATE__ · v__VERSION__";
const gm=new Map();D.forEach(x=>{if(x.grp&&!gm.has(x.grp))gm.set(x.grp,x.gord)});
$("grp").append(new Option(L.allg,""));[...gm.entries()].sort((a,b)=>a[1]-b[1]).forEach(([g])=>$("grp").append(new Option(g,g)));
function fillCats(){const g=$("grp").value,c0=$("cat").value,cs=[...new Set(D.filter(x=>!g||x.grp===g).map(x=>x.cat))].sort();
 $("cat").replaceChildren(new Option(L.all,""));cs.forEach(c=>$("cat").append(new Option(c,c)));if(cs.includes(c0))$("cat").value=c0}
fillCats();
[["score",L.s_score],["pct",L.s_pct],["rem",L.s_rem],["pts",L.s_pts],["cost",L.s_cost]].forEach(([v,t])=>$("so").append(new Option(t,v)));
function ap(n){const s=el("span","ap");s.title=L.aptitle;s.append(document.createTextNode(n.toLocaleString()+" "));
 const v=el("img","apx");v.src=APIMG;v.alt="AP";s.append(v);return s}
const coin=(id,u)=>'<svg class="co" role="img" aria-label="'+u+'"><use href="#'+id+'"/></svg>';
function money(v){v=Math.round(v);const g=Math.floor(v/10000),s=Math.floor(v%10000/100),c=v%100,u=L.u;
 return (g?'<span class="g">'+g+'</span>'+coin("cg",u[0]):"")+((g||s)?'<span class="s">'+s+'</span>'+coin("cs",u[1]):"")+'<span class="c">'+c+'</span>'+coin("cc",u[2])}
function score(x){const c={prog:x.pct/100,low:1-Math.min(Math.log10(x.rem+1)/3,1),ap:Math.min(x.pts_left,10)/10,
 rew:x.rewards.some(y=>y.k!=="coins")?1:0,cost:x.cost!=null?1-Math.min(Math.log10(x.cost/10000+1)/3,1):.5};
 let t=0,s=0;for(const k in W0){t+=W[k];s+=W[k]*c[k]}return t?Math.round(1000*s/t)/10:0}
const wn=[["prog",L.w_prog],["low",L.w_low],["ap",L.w_ap],["rew",L.w_rew],["cost",L.w_cost]];
(function(){const b=$("wbox");wn.forEach(([k,t])=>{const r=el("label","wrow"),v=el("b","",W[k]),i=document.createElement("input");
 i.type="range";i.min=0;i.max=100;i.value=W[k];i.oninput=()=>{W[k]=+i.value;v.textContent=i.value;store.set("gw2f_w",W);shown=60;render()};
 r.append(el("span","",t),i,v);b.append(r)});
 const rs=el("button","ghost",L.wreset);rs.onclick=()=>{W=Object.assign({},W0);store.set("gw2f_w",W);
  b.querySelectorAll("input").forEach((i,n)=>{i.value=W[wn[n][0]];i.nextSibling.textContent=i.value});render()};b.append(rs)})();
const RAR={Junk:"#aaaaaa",Basic:"#9a9a9a",Fine:"#62a4da",Masterwork:"#1a9306",Rare:"#d9b60b",Exotic:"#ffa405",Ascended:"#fb3e8d",Legendary:"#7b3fc4"};
const GL={
 item:'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="4" fill="#8a7a5c"/><path d="M7 9l5-3 5 3v6l-5 3-5-3z" fill="none" stroke="#f4ecd6" stroke-width="1.6" stroke-linejoin="round"/><path d="M7 9l5 3 5-3M12 12v6" fill="none" stroke="#f4ecd6" stroke-width="1.4"/></svg>',
 title:'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="4" fill="#2f7d4f"/><path d="M12 6l1.7 3.6 3.9.5-2.9 2.7.8 3.9L12 14.7 8.5 16.7l.8-3.9-2.9-2.7 3.9-.5z" fill="#e8f6ec"/></svg>',
 mastery:'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="4" fill="#5b4a9e"/><path d="M12 5l5.5 7L12 19 6.5 12z" fill="#efeaff"/><path d="M12 8.5l2.6 3.5-2.6 3.5-2.6-3.5z" fill="#5b4a9e"/></svg>',
 coins:'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="4" fill="#3a3320"/><circle cx="12" cy="12" r="5.6" fill="#d9a521" stroke="#8a6410" stroke-width="1.2"/><circle cx="12" cy="12" r="2.6" fill="none" stroke="#fff3c4" stroke-width="1.1"/></svg>'};
const tip=el("div","tip");tip.hidden=true;document.body.append(tip);
function tipFill(y){tip.replaceChildren();const th=el("div","th");
 if(y.i){const im=el("img");im.src=y.i;im.alt="";im.referrerPolicy="no-referrer";if(RAR[y.q])im.style.borderColor=RAR[y.q];im.onerror=()=>im.remove();th.append(im)}
 const tn=el("div","tn",y.n||y.l);if(RAR[y.q])tn.style.color=RAR[y.q];th.append(tn);tip.append(th);
 if(y.d)tip.append(el("div","tl",y.d));(y.ln||[]).forEach(t=>tip.append(el("div","tl",t)));
 if(y.q)tip.append(el("div","tm",L.rar[y.q]||y.q));
 if(y.t)tip.append(el("div","tm",(L.typ[y.t]||y.t)+(y.dt?" — "+y.dt:"")));
 if(y.lv)tip.append(el("div","tm",L.lvl+" : "+y.lv));
 if(y.p){const p=el("div","tp"),sp=el("span");p.append(L.tpl+" ");sp.innerHTML=money(y.p);p.append(sp);tip.append(p)}}
function tipMove(e){const w=tip.offsetWidth,h=tip.offsetHeight;let x=e.clientX+16,yy=e.clientY+16;
 if(x+w>innerWidth-8)x=e.clientX-w-16;if(yy+h>innerHeight-8)yy=innerHeight-h-8;tip.style.left=Math.max(8,x)+"px";tip.style.top=Math.max(8,yy)+"px"}
function glyph(k){const s=el("span","rg");s.innerHTML=GL[k]||GL.item;return s}
function crown(c){const im=el("img","crown "+c);im.src=CRN;im.alt="";return im}
function ricon(y){if(y.k==="title")return crown("");if(y.k==="mastery"&&MAST[y.m]){const im=el("img","mi");im.src=MAST[y.m];im.alt="";return im}if(y.i){const im=el("img","ri");im.src=y.i;im.alt="";im.loading="lazy";im.referrerPolicy="no-referrer";im.onerror=()=>{im.replaceWith(glyph("item"))};return im}return glyph(y.k)}
function rchip(y){
 if(y.k==="coins"){const c=el("span","chip");c.style.paddingLeft="10px";c.title=y.l;c.innerHTML=money(y.v);return c}
 const c=y.u?el("a","chip"):el("span","chip");if(y.u){c.href=y.u;c.target="_blank";c.rel="noopener"}
 if(y.q&&RAR[y.q])c.style.borderColor=RAR[y.q];c.append(ricon(y),document.createTextNode(y.l));
 if(y.k==="item"){c.onmouseenter=e=>{tipFill(y);tip.hidden=false;tipMove(e)};c.onmousemove=tipMove;c.onmouseleave=()=>{tip.hidden=true}}else c.title=y.l;
 return c}
function dl(name,rows){const csv="\ufeff"+rows.map(r=>r.map(x=>'"'+String(x==null?"":x).replace(/"/g,'""')+'"').join(";")).join("\r\n");
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
$("csv").onclick=()=>{if(cur)dl("gw2_finisseur.csv",[L.csv,...cur])};
function subtabs(){const b=$("subtabs");b.hidden=tab!=="hom";if(tab!=="hom")return;b.replaceChildren();
 const cnt=k=>D.filter(x=>x.mode==="hom"&&x.hsub===k).length,items=[["gw2",L.hom2],["gw1",L.hom1]];
 if(sub==null){const f=items.find(([k])=>cnt(k));sub=f?f[0]:"gw2"}
 items.forEach(([k,t])=>{const e=el("button","tab sm"+(k===sub?" on":""),t);e.append(el("small","",cnt(k)));e.onclick=()=>{sub=k;shown=60;subtabs();render()};b.append(e)})}
function tabs(){const t=[["all",L.tab_all,D.length],...["pve","pvp","wvw","hom"].map(m=>[m,L["m_"+m],D.filter(x=>x.mode===m).length])];
 const b=$("tabs");b.replaceChildren();
 t.forEach(([id,n,k])=>{const e=el("button","tab"+(id===tab?" on":""),n);e.append(el("small","",k));e.onclick=()=>{tab=id;shown=60;tabs();render()};b.append(e)});subtabs()}
const sorts={score:(a,b)=>b._s-a._s,pct:(a,b)=>b.pct-a.pct,rem:(a,b)=>a.rem-b.rem,pts:(a,b)=>b.pts_left-a.pts_left,
 cost:(a,b)=>((a.cost==null)-(b.cost==null))||((a.cost||0)-(b.cost||0))};
function render(){
 D.forEach(x=>x._s=score(x));
 const q=$("q").value.toLowerCase().trim(),c=$("cat").value,mp=+$("mp").value,mc=$("mc").value;$("mpv").textContent=mp+"%";
 let r=D.filter(x=>(tab==="all"||x.mode===tab)&&(tab!=="hom"||x.hsub===sub)&&x.pct>=mp&&(!$("grp").value||x.grp===$("grp").value)&&(!c||x.cat===c)
  &&(!$("ms").checked||x.rewards.some(y=>y.k==="mastery"))&&(!$("rw").checked||x.rewards.some(y=>y.k!=="coins"))
  &&(!$("hc").checked||x.cost!=null)&&($("rp").checked||!x.rep)&&(!$("fv").checked||favs.has(x.id))&&($("sh").checked||!hid.has(x.id))
  &&(mc===""||(x.cost!=null&&x.cost<=mc*10000))&&(!q||(x.name+" "+x._d+" "+x.cat).toLowerCase().includes(q)));
 r.sort((a,b)=>(favs.has(b.id)-favs.has(a.id))||sorts[$("so").value](a,b));
 cur=r.map(x=>[x.id,x.name,x.cat,x.cur,x.max,x.pct,x.rem,x.pts_left,x._s,x.rewards.map(y=>y.l).join(" | "),x.rep?L.yes:"",x.cost==null?"":Math.round(x.cost/100)/100,L["m_"+x.mode]]);
 $("st").replaceChildren(r.length+" "+L.count+" · ",ap(r.reduce((s,x)=>s+x.pts_left,0)),document.createTextNode(" "+L.pl+(hid.size?" · "+hid.size+" "+L.hidn:"")));
 $("tabnote").hidden=tab!=="hom";$("tabnote").textContent=sub==="gw1"?L.hom1_note:L.hom_note;
 const m=$("list");m.replaceChildren();
 if(!r.length)m.append(el("div","empty",L.none));
 r.slice(0,shown).forEach(x=>{
  const card=el("div","card"+(hid.has(x.id)?" dim":"")),ic=el("div","ic"),bd=el("div","bd"),hd=el("div","hd"),h3=el("h3"),a=el("a","",x.name);
  a.href=x.url;a.target="_blank";a.rel="noopener";h3.append(a);
  if(x.rewards.some(y=>y.k==="title")){const cr=crown("sm");cr.title=L.hastitle;h3.append(cr)}
  if(x.url2){const w2=el("a","wk",x.l2+" ↗");w2.href=x.url2;w2.target="_blank";w2.rel="noopener";w2.title=L.w2t;h3.append(w2)}
  if(x.icon){const im=el("img");im.src=x.icon;im.alt="";im.loading="lazy";im.referrerPolicy="no-referrer";im.onerror=()=>im.remove();ic.append(im)}
  const isf=favs.has(x.id),ish=hid.has(x.id),acts=el("span","acts"),fb=el("button","cp"+(isf?" on":""),isf?"★":"☆"),hb=el("button","cp",ish?"↺":"✕");
  fb.title=L.fav;fb.onclick=()=>{toggle(favs,x.id,"gw2f_fav");render()};hb.title=ish?L.unhide:L.hide;hb.onclick=()=>{toggle(hid,x.id,"gw2f_hid");render()};
  acts.append(fb,hb);hd.append(h3,acts);bd.append(hd);
  const meta=el("div","meta");meta.append(tag(L["m_"+x.mode],x.mode));
  if(x.rep)meta.append(tag("∞ "+L.repchip+(x.repeated?" ×"+x.repeated:""),"rep"));
  meta.append(el("span","",x.cat+(x.grp?" · "+x.grp:"")),tag(L.s_score+" "+x._s,"sc"));bd.append(meta);
  if(x._d)bd.append(el("div","req",x._d));
  const pb=el("div","pb"),pi=el("div");pi.style.width=x.pct+"%";pb.append(pi);bd.append(pb);
  bd.append(el("div","det",x.cur.toLocaleString()+" / "+x.max.toLocaleString()+" · "+x.pct+"% · "+L.left+" "+x.rem.toLocaleString()));
  if(x.next||x.pts_left){const d=el("div","det");
   if(x.next)d.append(L.tier+": +"+x.next.gap.toLocaleString()+" = ",ap(x.next.pts));
   if(x.pts_left)d.append((x.next?" · ":"")+L.tot+" ",ap(x.pts_left));bd.append(d)}
  if(x.cost!=null||x.cost_unk){const d=el("div","det");d.title=L.costtip;
   if(x.cost!=null){d.append(L.costlbl+" ≈ ");const sp=el("span");sp.innerHTML=money(x.cost);d.append(sp);if(x.cost_unk)d.append(" (+"+x.cost_unk+" "+L.unk+")")}
   else d.append(L.costlbl+" : ? ("+x.cost_unk+" "+L.unk+")");bd.append(d)}
  if(x.rewards.length){const ch=el("div","chips");x.rewards.forEach(y=>ch.append(rchip(y)));bd.append(ch)}
  if(x.missing.length||x.more){const d=el("details","m"),s=el("summary","",L.missing+" ("+(x.missing.length||x.more)+")");d.append(s);
   d.append(el("div","",x.missing.length?x.missing.join(" · "):L.more.replace("{n}",x.more)));bd.append(d)}
  card.append(ic,bd);m.append(card)});
 $("more").hidden=r.length<=shown;
}
["auto","1","2","3","4"].forEach(v=>$("cols").append(new Option(L.colsl+" : "+(v==="auto"?L.auto:v),v)));
$("cols").value=store.get("gw2f_cols","auto");
function applyCols(){const v=$("cols").value;store.set("gw2f_cols",v);$("list").style.setProperty("--gc",v==="auto"?"repeat(auto-fill,minmax(400px,1fr))":"repeat("+v+",minmax(0,1fr))")}
$("cols").addEventListener("input",applyCols);applyCols();
["q","grp","cat","mp","mc","rw","ms","hc","rp","fv","sh","so"].forEach(i=>$(i).addEventListener("input",()=>{if(i==="grp")fillCats();shown=60;render()}));
$("more").onclick=()=>{shown+=60;render()};
tabs();render();
</script></body></html>"""


def write_outputs(rows, args):
    L = TXT[args.lang]
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    data = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    page = (HTML.replace("__LANG__", args.lang).replace("__TITLE__", html.escape(L["title"]))
            .replace("__L__", json.dumps(L, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__VERSION__", __version__).replace("__MODES__", json.dumps(args.modes)).replace("__META__", json.dumps(getattr(args, "_meta", {}))).replace("__REPDEF__", "true" if args.include_repeatable else "false").replace("__MASTERY__", json.dumps({k: "data:image/png;base64," + MASTERY_ICONS[k] for k in {y["m"] for r in rows for y in r["rewards"] if y.get("m")}})).replace("__APICON__", AP_ICON).replace("__TITLEICON__", TITLE_ICON).replace("__DATA__", data).replace("__DATE__", datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
    out = os.path.abspath(args.output)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    say(f"Rapport : {out}", f"Report: {out}")
    if args.csv:
        p = os.path.join(os.path.dirname(out), f"gw2_finisseur_{stamp}.csv")
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";" if args.lang == "fr" else ",")
            w.writerow(L["csv"])
            for r in rows:
                w.writerow([r["id"], r["name"], r["cat"], r["cur"], r["max"], r["pct"], r["rem"], r["pts_left"],
                            r["score"], " | ".join(x["l"] for x in r["rewards"]), "oui" if r["rep"] and args.lang == "fr" else ("yes" if r["rep"] else ""),
                            "" if r["cost"] is None else round(r["cost"] / 10000, 2),
                            {"pve": "JcE" if args.lang == "fr" else "PvE", "pvp": "JcJ" if args.lang == "fr" else "PvP", "wvw": "McM" if args.lang == "fr" else "WvW",
                             "hom": "Panthéon" if args.lang == "fr" else "Hall of Monuments"}[r["mode"]]])
        print("CSV :", p)
    return out


def pause():
    try:
        input("\n" + ("Appuyez sur Entrée pour fermer… " if LANG == "fr" else "Press Enter to close… "))
    except EOFError:
        pass


def ask_lang():
    while True:
        v = input("Langue / Language [fr/en] (Entrée = fr) : ").strip().lower() or "fr"
        if v in ("fr", "en"):
            return v


def ask_key():
    say("\nCollez votre clé API GW2 (permissions : account + progression).\n"
        "La saisie est visible pour permettre le collage : ne montrez pas votre écran.",
        "\nPaste your GW2 API key (permissions: account + progression).\n"
        "Input is visible so that pasting works: do not show your screen.")
    k = input("> ").strip()
    if not k:
        raise SystemExit("Aucune clé fournie." if LANG == "fr" else "No key provided.")
    return k


def main():
    global LANG, STORE
    ap = argparse.ArgumentParser(description="Le Finisseur : succès GW2 presque terminés / nearly-done achievements")
    ap.add_argument("--version", action="version", version=f"Le Finisseur {__version__}")
    ap.add_argument("--lang", choices=["fr", "en"], default="fr")
    ap.add_argument("--key", help="Clé API (sinon variable GW2_API_KEY, sinon saisie)")
    ap.add_argument("--output", help="Fichier HTML de sortie (défaut : gw2_finisseur.html à côté du programme)")
    ap.add_argument("--csv", action="store_true", help="Écrit aussi un CSV horodaté")
    ap.add_argument("--include-resets", action="store_true", help="Inclure quotidiens/hebdo/mensuels")
    ap.add_argument("--include-repeatable", action="store_true", help="Afficher les répétables par défaut (sinon case à cocher dans le rapport)")
    ap.add_argument("--include-uncategorized", action="store_true", help="Garder les succès sans catégorie (sous-catégorie « ? »)")
    ap.add_argument("--include-historical", action="store_true", help="Garder les succès des catégories Historique, Saisons JcJ d'héritage et Événements bonus")
    ap.add_argument("--modes", default="pve,pvp,wvw", help="Onglet affiché au départ : pve, pvp, wvw ou hom (Panthéon) ; sinon « Tous »")
    ap.add_argument("--wvw-cat", action="append", default=[], metavar="NOM", help="Forcer une catégorie ou sous-catégorie (nom exact) en McM ; répétable")
    ap.add_argument("--hom-cat", action="append", default=[], metavar="NOM", help="Forcer une catégorie (nom exact) dans l'onglet Panthéon ; répétable")
    ap.add_argument("--pvp-cat", action="append", default=[], metavar="NOM", help="Forcer une catégorie ou sous-catégorie (nom exact) en JcJ ; répétable")
    ap.add_argument("--no-skin-prices", action="store_true", help="Ne pas chiffrer les apparences (évite la construction de l'index)")
    ap.add_argument("--no-prices", action="store_true", help="Ne pas interroger le Comptoir (pas de coût pour finir)")
    ap.add_argument("--cost-max-items", type=int, default=100, help="Chiffrer seulement les collections avec au plus N éléments manquants")
    ap.add_argument("--max-bits", type=int, default=15, help="Nb max d'éléments manquants listés par succès")
    ap.add_argument("--refresh", action="store_true", help="Reconstruire les caches (données statiques 14 j, index des apparences 30 j)")
    ap.add_argument("--cache-dir", default=app_dir(), help="Dossier des fichiers de cache")
    ap.add_argument("--no-open", action="store_true")
    interactive = len(sys.argv) == 1
    args = ap.parse_args()
    if interactive:
        print(f"=== Le Finisseur / The Finisher v{__version__} — Guild Wars 2 ===\n")
        args.lang = ask_lang()
    LANG = args.lang
    args.output = args.output or os.path.join(app_dir(), "gw2_finisseur.html")
    args.wvw_cat = [c.strip().lower() for c in args.wvw_cat]
    args.pvp_cat = [c.strip().lower() for c in args.pvp_cat]
    args.hom_cat = [c.strip().lower() for c in args.hom_cat]
    args.modes = [m for m in args.modes.lower().replace(";", ",").split(",") if m in ("pve", "pvp", "wvw", "hom")] or ["pve", "pvp", "wvw"]
    code = 0
    try:
        key = args.key or os.environ.get("GW2_API_KEY") or ask_key()
        STORE = Store(os.path.join(args.cache_dir, f"gw2_finisseur_cache_{args.lang}.json"), args.refresh)
        rows = collect(args, key)
        out = write_outputs(rows, args)
        if not args.no_open:
            webbrowser.open(pathlib.Path(out).as_uri())
    except ApiError as e:
        if e.code in (400, 401, 403):
            say(f"Erreur : clé API refusée ou permissions insuffisantes ({e}).", f"Error: API key rejected or missing permissions ({e}).")
        else:
            say(f"Erreur API : {e}", f"API error: {e}")
        code = 1
    except SystemExit as e:
        if e.code not in (None, 0):
            print(e.code)
            code = 1
    except KeyboardInterrupt:
        code = 1
    finally:
        if STORE:
            STORE.save()
    if interactive:
        pause()
    sys.exit(code)


if __name__ == "__main__":
    main()
