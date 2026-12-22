"""French singular polite address. Leave names, VO and unknown conjugations alone."""

import re


def pairs(spec):
    return dict(word.split(":") for word in spec.split())


VERBS = pairs("""
seras:serez iras:irez irais:iriez sauves:sauvez es:êtes as:avez vas:allez fais:faites dis:dites peux:pouvez puis:pouvez veux:voulez
dois:devez sais:savez viens:venez reviens:revenez deviens:devenez tiens:tenez obtiens:obtenez
vois:voyez crois:croyez bois:buvez lis:lisez écris:écrivez vis:vivez suis:suivez
prends:prenez reprends:reprenez apprends:apprenez comprends:comprenez surprends:surprenez
connais:connaissez reconnais:reconnaissez apparais:apparaissez disparais:disparaissez
mets:mettez permets:permettez promets:promettez transmets:transmettez
pars:partez sors:sortez dors:dormez sers:servez sens:sentez mens:mentez
entends:entendez attends:attendez perds:perdez descends:descendez réponds:répondez
rends:rendez défends:défendez crains:craignez rejoins:rejoignez atteins:atteignez
meurs:mourez cours:courez ouvres:ouvrez offres:offrez souffres:souffrez
rappelles:rappelez appelles:appelez souviens:souvenez envoies:envoyez reçois:recevez
essaies:essayez essayes:essayez fuis:fuyez ris:riez bats:battez
choisis:choisissez réussis:réussissez agis:agissez finis:finissez réfléchis:réfléchissez
obéis:obéissez saisis:saisissez utilises:utilisez conduis:conduisez détruis:détruisez
traduis:traduisez construis:construisez apportes:apportez
espères:espérez préfères:préférez achètes:achetez lèves:levez protèges:protégez
étais:étiez avais:aviez faisais:faisiez allais:alliez voulais:vouliez voyais:voyiez
savais:saviez devais:deviez pouvais:pouviez croyais:croyiez attendais:attendiez
sois:soyez aies:ayez saches:sachiez fasses:fassiez ailles:alliez puisses:puissiez
""")
IMPERATIVE = pairs("""
attends:attendez regarde:regardez cherche:cherchez écoute:écoutez laisse:laissez
dis:dites viens:venez reste:restez fais:faites sois:soyez aie:ayez vas:allez va:allez
prends:prenez arrête:arrêtez suis:suivez sauve:sauvez tiens:tenez retourne:retournez
donne:donnez approche:approchez essaie:essayez oublie:oubliez
rejoins:rejoignez prépare:préparez dépêche:dépêchez méfie:méfiez calme:calmez
dégage:dégagez ouvre:ouvrez ferme:fermez baisse:baissez active:activez
crois:croyez rappelle:rappelez protège:protégez lâche:lâchez pardonne:pardonnez
tire:tirez continue:continuez explique:expliquez montre:montrez parle:parlez
""")


def conjugate(word):
    if word in VERBS:
        return VERBS[word]
    if word.endswith("ras") and len(word) > 4:
        return word[:-2] + "ez"
    if word.endswith("rais") and len(word) > 4:
        return word[:-3] + "iez"
    if word.endswith("es") and len(word) > 3:
        return word[:-1] + "z"
    return None


def capital(src, dst):
    return dst[:1].upper() + dst[1:] if src[0].isupper() else dst


_WORD = r"[a-zà-öø-ÿœ]+"
_SUBJECT = re.compile(
    r"\b(tu)\s+((?:(?:ne|me|te|le|la|les|lui|leur|nous|en|y|vous)\s+|[ntml]['’])*)("
    + _WORD
    + r")\b",
    re.I,
)
_INV = re.compile(r"\b(" + _WORD + r")-tu\b", re.I)
_CMD = re.compile(
    r"(^|(?<=, )(?=laisse-moi|dis-moi|donne-moi)|[.!?…]\s*|\b(?:amiral|capitaine|commandant|admiral),\s+)("
    + "|".join(IMPERATIVE)
    + r")\b(?!-(?:je|vous|ils?|elles?|on)\b)",
    re.I,
)


def formalize(text):
    text, sep, original = text.partition(" [VO : ")

    # Preserve Klingon/Vulcan names such as T'Pol and T'Kuvma.
    def subject(m):
        v = conjugate(m[3].lower())
        if not v:
            return m[0]
        return capital(m[1], "vous") + " " + m[2] + v

    def inversion(m):
        v = conjugate(m[1].lower())
        return capital(m[1], v) + "-vous" if v else m[0]

    converted = _SUBJECT.sub(subject, _INV.sub(inversion, text))
    # Avoid mixing registers when the main verb is outside the local lexicon.
    if re.search(r"\btu\s+", converted, re.I):
        return text + sep + original
    text = converted
    text = re.sub(
        r"\b([Aa])ide-(?=moi|nous|le|la|les|toi)",
        lambda m: capital(m[1], "aidez-"),
        text,
    )
    text = _CMD.sub(lambda m: m[1] + capital(m[2], IMPERATIVE[m[2].lower()]), text)
    text = re.sub(
        r"\b([Ss])’il te plaît", lambda m: capital(m[1], "s’il vous plaît"), text
    )
    text = re.sub(r"\b([Tt])['’]es\b", lambda m: capital(m[1], "vous êtes"), text)
    text = re.sub(
        r"\b([Tt])['’](?=[a-zà-öø-ÿœ])", lambda m: capital(m[1], "vous "), text
    )

    def replace(m):
        return capital(
            m[0],
            {"te": "vous", "toi": "vous", "ta": "votre", "tes": "vos", "ton": "votre"}[
                m[0].lower()
            ],
        )

    text = re.sub(
        r"\b(?:te|toi|ta|tes|(?<!un )(?<!le )(?<!du )(?<!ce )(?<!son )(?<!mon )(?<!changer de )ton)\b",
        replace,
        text,
        flags=re.I,
    )
    return text + sep + original
