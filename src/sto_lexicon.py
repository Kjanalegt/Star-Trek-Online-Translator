"""Local STO terminology. Direct orders use exact matches, other lines go to OPUS-MT."""

import re
from temporal_fr import temporal_fr, mission_line
from vouvoiement import formalize
from sto_french import battle_source, bridge_line, polish
from collections import Counter

DEFAULT_RULES = """Incoming hail = Incoming message
Shields up! = Raise shields!
U.S.S. = USS
"""
ORDERS = {
    "return fire": "Ripostez",
    "fire at will": "Feu à volonté",
    "raise shields and return fire": "Levez les boucliers et ripostez",
    "shields up and return fire": "Levez les boucliers et ripostez",
    "lower shields": "Abaissez les boucliers",
    "lower your shields": "Abaissez vos boucliers",
    "shields down": "Boucliers désactivés",
    "shields are down": "Les boucliers sont hors service",
    "red alert": "Alerte rouge",
    "go to red alert": "Alerte rouge",
    "yellow alert": "Alerte jaune",
    "battle stations": "À vos postes de combat",
    "all hands to battle stations": "Tout l’équipage aux postes de combat",
    "evasive maneuvers": "Manœuvres d’évitement",
    "brace for impact": "Préparez-vous à l’impact",
    "open a channel": "Ouvrez un canal de communication",
    "open a hailing frequency": "Ouvrez un canal de communication",
    "hailing frequencies open": "Canal de communication ouvert",
    "hail them": "Contactez-les",
    "hail the ship": "Contactez le vaisseau",
    "on screen": "Sur l’écran",
    "beam me up": "Téléportez-moi à bord",
    "beam us up": "Téléportez-nous à bord",
    "beam me down": "Téléportez-moi à la surface",
    "beam us down": "Téléportez-nous à la surface",
    "lock on to my signal": "Verrouillez mon signal",
    "energize": "Téléportation",
    "drop out of warp": "Sortez de distorsion",
    "take us out of warp": "Faites-nous sortir de distorsion",
    "go to warp": "Passez en distorsion",
    "full impulse": "Pleine impulsion",
    "go to full impulse": "Passez à pleine impulsion",
    "all stop": "Stoppez les moteurs",
    "engage the tractor beam": "Activez le rayon tracteur",
    "warp core breach imminent": "Rupture imminente du cœur de distorsion",
    "fire photon torpedoes": "Lancez les torpilles à photons",
    "fire phasers": "Feu avec les phaseurs",
    "cease fire": "Cessez le feu",
}
PREFIXES = ("U.S.S.", "I.K.S.", "R.R.W.", "I.R.W.", "C.S.S.", "I.S.S.")
SENSORS = re.compile(
    r"\b(i(?: am|['’]m)|we(?: are|['’]re)) (?:reading|picking up)"
    r"(?=\s+(?:(?!(?:book|about|report|log|article|crew|survivors|from|on|of)\b)[\w’-]+\s+){0,4}"
    r"(?:ships?|vessels?|life[- ]?forms?|signals?|signatures?|contacts?|anomal(?:y|ies)|radiation|cruisers?|warbirds?|energy readings?|distress calls?)\b)",
    re.I,
)


def glossary(source):
    rules, direct = {}, {}
    for i, line in enumerate(source.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        left, sep, right = line.partition("=")
        exact = right.startswith(">")
        if exact:
            right = right[1:]
        if not sep or not left.strip() or not right.strip():
            raise ValueError(
                f"Lexique, ligne {i} • utilisez anglais = anglais ou phrase => traduction"
            )
        (direct if exact else rules)[left.strip().casefold()] = right.strip()
    return rules, direct


def adapt(text, rules):
    entries, _ = glossary(rules)
    if entries:
        pattern = (
            r"(?<!\w)(?:"
            + "|".join(map(re.escape, sorted(entries, key=len, reverse=True)))
            + r")(?!\w)"
        )
        text = re.sub(
            pattern, lambda m: entries.get(m[0].casefold(), m[0]), text, flags=re.I
        )
    text = SENSORS.sub(
        lambda m: "I detect" if m[1][0].lower() == "i" else "We detect", text
    )
    text = re.sub(
        r"\bwe(?: are|['’]re) being hailed by\b",
        "We are receiving a message from",
        text,
        flags=re.I,
    )
    text = re.sub(
        r"\bwe(?: are|['’]re) receiving a hail\b",
        "We are receiving a message",
        text,
        flags=re.I,
    )
    for prefix in PREFIXES[1:]:
        text = text.replace(prefix + " ", prefix.replace(".", "") + " ")
    return text


# Check each sentence independently. Decimal separators can change in French.

_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_STAR = re.compile(r"(?<![\w.,-])(\d+) +([A-Z][a-zA-Z]{2,})\b")
_TOKEN = re.compile(r"ZQX[A-Z]{2}", re.I)


def numbers(text):
    return Counter(n.replace(",", ".") for n in _NUMBER.findall(text))


def preserve_numbers(source, value, translate):
    expected = numbers(source)
    if not expected or numbers(value) == expected:
        return value

    # Restore a missing catalogue number only beside its unique surviving name.
    for number, name in _STAR.findall(source):
        if numbers(value)[number] >= expected[number]:
            continue
        word = r"\b" + re.escape(name) + r"\b"
        if len(re.findall(word, source)) != 1 or len(re.findall(word, value)) != 1:
            continue
        match = re.search(word, value)
        if re.search(r"\d\s*$", value[: match.start()]):
            continue
        value = re.sub(word, number + " " + name, value, count=1)
    if numbers(value) == expected:
        return value

    # One extra local inference only when a number was lost or changed.
    matches = _NUMBER.findall(source)
    if len(matches) <= 26 and not _TOKEN.search(source):
        mapping = {"ZQXA" + chr(65 + i): v for i, v in enumerate(matches)}
        keys = iter(mapping)
        masked = _NUMBER.sub(lambda _: next(keys), source)
        retry = translate(masked)
        if Counter(t.upper() for t in _TOKEN.findall(retry)) == Counter(mapping.keys()):
            restored = _TOKEN.sub(lambda m: mapping[m[0].upper()], retry)
            if numbers(restored) == expected:
                return restored
    # Keep the original visible rather than guessing which quantity goes where.
    return value + " [VO : " + source + "]"


def translate_sto(text, rules, translate, enhanced=True, formal=True):
    entries, direct = glossary(rules)
    defaults, _ = glossary(DEFAULT_RULES)
    custom = [k for k, v in entries.items() if defaults.get(k) != v]
    lines = []
    for paragraph in text.split("\n"):
        values = []
        for sentence in re.split(r'(?<=[.!?])\s+(?=[A-Z"“])', paragraph.strip()):
            if not sentence:
                continue
            if values and (
                any(values[-1].endswith(prefix) for prefix in PREFIXES)
                or (
                    enhanced
                    and values[-1].endswith(
                        ("Mr.", "Mrs.", "Dr.", "Lt.", "Cmdr.", "Capt.")
                    )
                )
            ):
                values[-1] += " " + sentence
            else:
                values.append(sentence)
        result = []
        for sentence in values:
            key = sentence.casefold()
            if key in direct:
                result.append(direct[key])
                continue
            refine = enhanced and not any(k in key for k in custom)
            if refine:
                line = mission_line(sentence) or bridge_line(sentence)
                if line:
                    result.append(line)
                    continue
            command = ORDERS.get(key.rstrip("!.").strip())
            if command:
                result.append(
                    command
                    + (
                        " !"
                        if sentence.endswith("!")
                        else "." if sentence.endswith(".") else ""
                    )
                )
                continue
            source = adapt(sentence, rules)
            if refine:
                source = re.sub(r"\bMr\. President\b", "Mister President", source)
                source = re.sub(r"\bMr\. (?=[A-Z])", "Mister ", source)
                source = re.sub(r"\bDr\. (?=[A-Z])", "Doctor ", source)
            if refine:
                source = battle_source(source)
            value = preserve_numbers(source, translate(source), translate)
            for prefix in PREFIXES:
                short = prefix.replace(".", "")
                if prefix in sentence and short + " " not in sentence:
                    value = re.sub(r"\b" + short + r"(?=\s)", prefix, value)
            if refine:
                value = temporal_fr(source, polish(source, value))
            if formal:
                value = formalize(value)
            result.append(value)
        lines.append(" ".join(result))
    return "\n".join(lines)
