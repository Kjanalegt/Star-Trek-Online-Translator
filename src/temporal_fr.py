"""Context-limited STO localizations. Never infer the objective from a French verb alone."""

import re

_LINES = {
    "regroup and return fire": "Regroupez-vous et ripostez",
    "regroup and fire back": "Regroupez-vous et ripostez",
    "all ships, fire at will": "À tous les vaisseaux, feu à volonté",
    "all ships, open fire": "À tous les vaisseaux, ouvrez le feu",
    "take cover": "À couvert",
    "cover me": "Couvrez-moi",
    "covering fire": "Tir de couverture",
    "provide covering fire": "Assurez un tir de couverture",
    "smoke grenade": "Grenade fumigène",
    "smoke grenade away": "Grenade fumigène lancée",
    "plasma grenade away": "Grenade à plasma lancée",
    "photon grenade away": "Grenade à photons lancée",
    "frag grenade away": "Grenade à fragmentation lancée",
    "grenade away": "Grenade lancée",
    "deploying quantum mortar": "Déploiement du mortier quantique",
    "deploying shield generator": "Déploiement du générateur de bouclier",
    "deploying chroniton mine barrier": "Déploiement d’un barrage de mines à chronitons",
    "applying stasis field": "Activation du champ de stase",
    "applying tachyon harmonic": "Activation de l’harmonique tachyonique",
    "administering medical tricorder": "Utilisation du tricordeur médical",
    "scanning for life signs": "Recherche de signes de vie",
    "more krenim": "Encore des Krenim",
    "do not fire on the target": "Ne tirez pas sur la cible",
    "security alert": "Alerte de sécurité",
    "initiate full lockdown": "Verrouillez toutes les issues",
    "engage full lockdown": "Verrouillez toutes les issues",
    "everyone stay where you are": "Que personne ne bouge",
    "look out": "Attention",
    "personal log, supplemental": "Journal personnel, complément",
    "captain's log, supplemental": "Journal du capitaine, complément",
    "download complete": "Téléchargement terminé",
    "time is of the essence": "Le temps presse",
    "the more the merrier": "Plus on est de fous, plus on rit",
    "the more, the merrier": "Plus on est de fous, plus on rit",
    "new khitomer": "New Khitomer",
    "welcome to new khitomer": "Bienvenue à New Khitomer",
    "travel to the new romulus system in the beta quadrant": "Rejoignez le système de New Romulus dans le quadrant Bêta",
    "return to your ship": "Regagnez votre vaisseau",
    "return to your ships": "Regagnez vos vaisseaux",
    "protect the temporal sensor array": "Protégez le réseau de capteurs temporels",
    "defend the temporal sensor array": "Défendez le réseau de capteurs temporels",
    "stay focused on the array": "Concentrez-vous sur le réseau de capteurs",
    "are you ready to go": "Êtes-vous prêt à partir",
    "are you ready to leave": "Êtes-vous prêt à partir",
    "are you ready to return to the future": "Êtes-vous prêt à retourner dans le futur",
}


def mission_line(sentence):
    s = sentence.strip().replace("’", "'").replace("…", "...")
    core = s.rstrip(".!?").strip()
    end = s[len(core) :].strip()
    punct = {"!": " !", "?": " ?", ".": ".", "...": "…", "": ""}.get(end)
    if punct is None:
        return None
    line = _LINES.get(core.casefold())
    if line:
        return line + punct
    m = re.fullmatch(r"stardate\s*[: ]?\s*(\d+(?:[.,]\d+)?)", core, re.I)
    if m:
        return "Date stellaire " + m[1] + punct
    m = re.fullmatch(
        r"(defeat|defend|protect) (?:the )?Krenim forces and (rescue|save|free) the delegates",
        core,
        re.I,
    )
    if m:
        verb = {"defeat": "Neutralisez", "defend": "Défendez", "protect": "Protégez"}[
            m[1].lower()
        ]
        return (
            verb
            + " les forces des Krenim et "
            + ("libérez" if m[2].lower() == "free" else "sauvez")
            + " les délégués"
            + punct
        )
    m = re.fullmatch(
        r"(?:(?:look out|watch out|warning|careful)[ ,!:–—-]+)?more (Krenim|Na'kuhl|Borg|Tzenkethi|Klingons|Romulans)(?: (?:troops|soldiers))?(?: are)? beaming in",
        core,
        re.I,
    )
    if m:
        group = {
            "krenim": "krenim",
            "na'kuhl": "na’kuhl",
            "borg": "borgs",
            "tzenkethi": "tzenkethis",
            "klingons": "klingons",
            "romulans": "romuliens",
        }[m[1].lower()]
        return (
            ("Attention, de" if not core.lower().startswith("more") else "De")
            + " nouveaux renforts "
            + group
            + " se téléportent sur place"
            + punct
        )
    if re.fullmatch(
        r"all hands[.,! ]+brace (?:yourselves )?for (?:the )?temporal shift[.,! ]+now",
        core,
        re.I,
    ):
        return "Tout l’équipage, préparez-vous au décalage temporel… maintenant" + punct
    return None


def temporal_fr(source, value):
    if " [VO : " in value:
        return value
    en = source.casefold().replace("’", "'")
    # Use both languages to disambiguate astronomy, sensors and military jargon.
    if "temporal accords" in en:
        value = re.sub(
            r"\b[Aa]ccords [Tt]empora(?:ux|ls)\b", "Accords temporels", value
        )
    if "gentlebeing" in en or "gentle being" in en:
        value = re.sub(r"Bienvenue, (?:être doux|doux être), à", "Bienvenue à", value)
    if "temporal agent" in en:
        value = value.replace("Agent temporaire", "Agent temporel").replace(
            "agent temporaire", "agent temporel"
        )
    if "preemptive strike" in en or "pre-emptive strike" in en:
        value = value.replace("grève préventive", "frappe préventive")
    if "return fire" in en:
        value = value.replace("retournez le feu", "ripostez").replace(
            "retourner le feu", "riposter"
        )
    if "sensor array" in en:
        value = re.sub(
            r"\b(?:détecteur temporal(?: Array)?|tableau de capteurs temporels|tableau de capteur temporel)\b",
            "réseau de capteurs temporels",
            value,
        )
    if "sensor array" in en and ("lose" in en or "protect" in en or "defend" in en):
        value = re.sub(r"\b(ce|le) tableau\b", r"\1 réseau de capteurs", value)
    if "hailing us" in en or "hailed us" in en:
        value = (
            value.replace("nous salue", "nous appelle")
            if "nous saluent" not in value
            else value.replace("nous saluent", "nous appellent")
        )
    if (
        "reading" in en
        and re.search(
            r"\b(?:structure|anomalies|anomaly|na'kuhl|signatures?|life signs?|energy readings?)\b",
            en,
        )
        and not re.search(
            r"\b(?:book|log|article|report|about|manual|letter|message|file)\b", en
        )
    ):
        value = re.sub(r"\b([Jj]e (?:ne )?)lis\b", r"\1détecte", value)
        value = re.sub(r"\b([Nn]ous (?:ne )?)lisons\b", r"\1détectons", value)
    if "logs" in en and any(
        w in en
        for w in (
            "temporal",
            "personal",
            "computer",
            "research",
            "files",
            "database",
            "ship",
        )
    ):
        value = re.sub(r"\b(?:grumes|bûches)\b", "journaux", value).replace(
            "journaux devraient maintenant être protégées",
            "journaux devraient maintenant être protégés",
        )
    if "cleared" in en and "interaction" in en:
        value = (
            value.replace(
                "nettoyés pour des interactions",
                "autorisés à participer à des échanges",
            )
            .replace("échanges intertemporelles", "échanges intertemporels")
            .replace("échanges transtemporelles", "échanges transtemporels")
        )
    if "star" in en and "na'kuhl" in en:
        value = re.sub(
            r"la star de Na['’]kuhl", "l’étoile de Na’kuhl", value, flags=re.I
        )
    if "dregs" in en:
        value = value.replace(
            "les dregs de la galaxie", "la lie de la galaxie"
        ).replace("les dregs amers de l'échec", "l’amertume de l’échec")
    if "hands full" in en:
        value = value.replace("avons les mains pleines avec", "avons fort à faire avec")
    if "packs" in en and "punch" in en:
        value = value.replace(
            "fait un sacré coup de poing", "dispose d’une sacrée puissance de feu"
        )
    if "if memory serves" in en:
        value = value.replace("si la mémoire sert", "si ma mémoire est bonne")
    if "of late" in en:
        value = value.replace(
            "projet secret de tard", "projet secret ces derniers temps"
        )
    if "wipe" in en and "history" in en:
        value = value.replace("essuyé", "effacé").replace("essuyerons", "effacerons")
    if re.search(r"\b(?:star)?ships?\b", en) and not re.search(
        r"\b(?:sea|ocean|maritime|sailing|sailboat|water)\b", en
    ):
        value = re.sub(r"\bnavires\b", "vaisseaux", value)
        value = re.sub(r"\bnavire\b", "vaisseau", value)
    if "ready to" in en:
        value = value.replace("Vous êtes prêt à partir ?", "Êtes-vous prêt à partir ?")
    if "to like you" in en or "growing on me" in en:
        value = re.sub(
            r"commence à (?:t['’]aimer|vous aimer)", "commence à vous apprécier", value
        )
    if "to end you" in en:
        value = value.replace("pour te mettre fin", "pour en finir avec vous")
    if "security" in en:
        value = value.replace(
            "Lancez le verrouillage complet", "Verrouillez toutes les issues"
        )
    if "plenty to talk about" in en:
        value = value.replace(
            "vous en aurez assez de parler", "vous aurez beaucoup à vous dire"
        )
    if "to take off" in en or "flew off" in en:
        value = value.replace("pris l'avion pour", "décollé pour")
    if "accolade complete" in en:
        value = value.replace("Accolade terminée", "Distinction obtenue")
    # Preserve decimal points and timecodes, only separate sentence punctuation.
    return re.sub(r"(?<=[\w»])([!?;])", r" \1", value)
