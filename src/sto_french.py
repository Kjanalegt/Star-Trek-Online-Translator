"""Optional, local French refinements. Do not apply to Luna or literal overrides."""

import re

# Only complete bridge orders. Ambiguous words in longer sentences stay with OPUS.
BRIDGE = {
    "all hands, battle stations": "Tout l’équipage aux postes de combat",
    "all hands to battle stations": "Tout l’équipage aux postes de combat",
    "all hands, brace for impact": "Tout l’équipage, préparez-vous à l’impact",
    "take evasive action": "Manœuvres d’évitement",
    "initiate evasive maneuvers": "Effectuez des manœuvres d’évitement",
    "hold your fire": "Ne tirez pas",
    "hold fire": "Ne tirez pas",
    "stand down": "Levez l’alerte",
    "stand down from red alert": "Levez l’alerte rouge",
    "stand down weapons": "Désactivez les armes",
    "disengage the tractor beam": "Désactivez le rayon tracteur",
    "target their weapons": "Visez leurs systèmes d’armement",
    "target their engines": "Visez leurs moteurs",
    "divert power to shields": "Transférez l’énergie vers les boucliers",
    "divert power to the shields": "Transférez l’énergie vers les boucliers",
    "all power to shields": "Toute l’énergie aux boucliers",
    "lock phasers": "Verrouillez les phaseurs sur la cible",
    "prepare to beam down": "Préparez-vous à vous téléporter à la surface",
    "prepare to beam up": "Préparez-vous à être téléportés à bord",
    "prepare for boarding": "Préparez-vous à l’abordage",
    "open a secure channel": "Ouvrez un canal sécurisé",
    "put them on screen": "Affichez-les à l’écran",
    "they are not responding to our hails": "Ils ne répondent pas à nos appels",
    "they're not responding to our hails": "Ils ne répondent pas à nos appels",
    "we're taking heavy fire": "Nous essuyons des tirs nourris",
    "we are taking heavy fire": "Nous essuyons des tirs nourris",
    "we're under heavy fire": "Nous essuyons des tirs nourris",
    "we are under heavy fire": "Nous essuyons des tirs nourris",
    "they have opened fire on us": "Ils ont ouvert le feu sur nous",
    "they've opened fire on us": "Ils ont ouvert le feu sur nous",
    "we must hold the line": "Nous devons tenir nos positions",
    "hold the line": "Tenez vos positions",
    "we're being boarded": "Des intrus montent à bord",
    "intruder alert": "Alerte intrusion",
    "away team, report": "Équipe de débarquement, au rapport",
}
_RANKS = {
    "captain": "Capitaine",
    "admiral": "Amiral",
    "commander": "Commandant",
    "general": "Général",
}
# Restrict the idiom to the verb and its combat complement, not a rendezvous
# or a place such as "in Battle Group Omega".
_FIGHT = re.compile(
    r"\b(meet|meets|meeting|met)(\s+(?:them|him|her|us|the (?:Tzenkethi|Lukari|Borg|Klingons|Romulans|Dominion))"
    r"\s+in (?:battle|combat))(?=$|[.,!?:;…]|\s+(?:again|once|today|tomorrow|at|before|and|or|if|when)\b)",
    re.I,
)
_FORMS = {"meet": "face", "meets": "faces", "meeting": "facing", "met": "faced"}


def battle_source(source):
    def replace(m):
        verb = _FORMS[m[1].lower()]
        return (verb.capitalize() if m[1][0].isupper() else verb) + m[2]

    return _FIGHT.sub(replace, source)


def bridge_line(sentence):
    m = re.fullmatch(
        r"(?:(captain|admiral|commander|general),\s+)?([^.!?]+)([.!]?)",
        sentence.replace("’", "'"),
        re.I,
    )
    if not m:
        return None
    phrase = BRIDGE.get(m[2].casefold())
    # Preserve the destination verbatim only for unambiguous numbered systems.
    course = re.fullmatch(
        r"[Ss]et (?:a )?course for (\d+ [A-Z][a-z]+|[A-Z][a-z]+ \d+|Deep Space Nine)",
        m[2],
    )
    if course:
        phrase = "Cap sur " + course[1]
    if not phrase:
        return None
    if m[1]:
        phrase = _RANKS[m[1].lower()] + ", " + phrase[0].lower() + phrase[1:]
    return phrase + (" !" if m[3] == "!" else m[3])


def polish(source, value):
    # Never edit the original retained by the numeric safeguard.
    if " [VO : " in value:
        return value
    if re.search(r"\bsecurity advis[oe]r to the Lukari(?=$|[,.!;?])", source, re.I):
        value = re.sub(
            r"\b(conseill(?:er|ère)) (?:en sécurité|de sécurité|à la sécurité) (?:du|des) Lukaris?\b",
            r"\1 à la sécurité des Lukaris",
            value,
            flags=re.I,
        )
    if _FIGHT.search(source) or re.search(
        r"\bface (?:the Tzenkethi|the Lukari) in battle\b", source, re.I
    ):
        value = re.sub(
            r"\baffronter les (Tzenkethi|Lukari) dans la bataille\b",
            r"affronter les \1 au combat",
            value,
        )
    for people in ("Lukari", "Tzenkethi"):
        # A people, not a ship class, a single officer, or an English proper name.
        if len(re.findall(rf"\b{people}\b", source, re.I)) != 1:
            continue
        if not re.search(
            rf"\bthe {people}(?=$|[,.;!?]|\s+(?:are|were|have|need|will|must|can|and|or|from|in battle|in combat)\b)",
            source,
            re.I,
        ):
            continue
        value = re.sub(
            rf"\b(les|des|aux) {people}\b",
            lambda m: m[1] + " " + people + "s",
            value,
            flags=re.I,
        )
        if re.search(
            rf"\b(?:protect|defend|help|save) the {people}(?=$|[.!?,;])", source, re.I
        ):
            value = re.sub(
                rf"\b(protéger|défendre|aider|sauver) le {people}\b",
                rf"\1 les {people}s",
                value,
                flags=re.I,
            )
    return value
