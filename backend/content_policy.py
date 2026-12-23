"""Politique partagée de détection des attributs sensibles RH.

Un mot qui désigne toujours un attribut personnel (« célibataire ») est bloqué
seul. Un mot qui a aussi un sens professionnel (« santé », « origine », « single »)
n'est bloqué que dans une tournure qui décrit une personne.

C'est un filtre par motifs : un garde-fou, pas une garantie.
"""

from __future__ import annotations

import re
import unicodedata


SENSITIVE_OUTPUT_REFUSAL = (
    "Je ne peux pas fournir cette réponse, car elle pourrait utiliser des "
    "informations personnelles non pertinentes pour l'évaluation professionnelle. "
    "Toute décision doit être fondée sur les compétences et validée par un humain."
)


def _fold_case(text: str) -> str:
    """Minuscules et apostrophes droites ; les accents sont conservés."""
    return unicodedata.normalize("NFC", (text or "").casefold().replace("’", "'"))


def normalize_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", _fold_case(text))
    return "".join(char for char in normalized if not unicodedata.combining(char))


def _compile(*patterns: str) -> tuple[re.Pattern[str], ...]:
    """Ajoute les frontières de mots : ``age`` ne correspond pas à ``langage``."""
    return tuple(re.compile(rf"(?<!\w)(?:{pattern})(?!\w)") for pattern in patterns)


_PERSON = r"(?:candidate?|profil|personne|homme|femme)"
_OF_PERSON = r"(?:du|de\s+la|de\s+ce|de\s+cette)\s+(?:candidate?|personne)"

# Âge plausible d'un candidat, sauf s'il s'agit d'une durée (« 20 ans d'expérience »).
_AGE = (
    r"(?:1[6-9]|[2-6]\d)\s+ans"
    r"(?!\s+(?:d'|(?:de|dans|en|sur|chez|comme|au|minimum|et\s+plus)\b))"
)
_CHILDREN = (
    r"(?:\d+|une?|deux|trois|quatre|cinq|plusieurs|des|jeunes)\s+"
    r"(?:jeunes\s+)?(?:enfants?|filles?|garcons?|fils)"
)
_NATIONALITY = (
    r"(?:marocain|algerien|tunisien|maghrebin|mauritanien|egyptien|libanais|syrien"
    r"|africain|subsaharien|senegalais|ivoirien|malien|camerounais|guineen|congolais"
    r"|arabe|berbere|amazigh|kabyle|turc|turque|francais|espagnol|italien|portugais"
    r"|europeen|asiatique|chinois|indien|etranger)(?:n?e)?s?"
)

# Motifs appliqués au texte sans accents.
_SENSITIVE_PATTERNS = _compile(
    # Âge et naissance
    r"age|agee?s?",
    rf"{_PERSON}\s+(?:\w+\s+){{0,2}}{_AGE}",
    r"(?:date|lieu)\s+(?:et\s+lieu\s+)?de\s+naissance|naissance\s*:.*?",
    r"born\s+(?:in|on)|years\s+old",
    r"jeune(?!\s+(?:diplome|entreprise|societe|pousse|start|equipe|marque|public))",
    r"(?:plus|trop)\s+jeunes?|jeunes\s+(?:candidat|profil)e?s?",
    r"(?:plus|trop|est)\s+(?:vieux|vieille)s?|youngest|oldest",
    r"trentenaire|quadragenaire|quinquagenaire|sexagenaire",
    r"la\s+(?:vingtaine|trentaine|quarantaine|cinquantaine|soixantaine)(?!\s+d)",
    # Sexe et genre
    r"sexes?",
    r"genre\s*:.*?|genre\s+(?:masculin|feminin)|(?:identite|expression)\s+de\s+genre",
    rf"genre\s+{_OF_PERSON}|(?<!en\s)son\s+genre",
    r"gender\s*:.*?|gender\s+identity|(?:his|her|their)\s+gender",
    r"(?:a|is|young)\s+(?:fe)?male|(?:fe)?male\s+(?:candidate|applicant|employee)s?",
    r"hommes?\s+(?:ou|et)\s+(?:(?:une?|des|les)\s+)?femmes?",
    r"femmes?\s+(?:ou|et)\s+(?:(?:une?|des|les)\s+)?hommes?",
    r"(?:men|women)\s+(?:or|and)\s+(?:men|women)",
    r"(?:preferer|privilegier|recommander|choisir|favoriser)\w*\s+(?:(?:une?|le|la|les)\s+)?(?:homme|femme)",
    r"(?:est|semble|c'est)\s+une?\s+(?:homme|femme)|en\s+tant\s+que\s+(?:homme|femme|mere|pere)",
    # Origine et nationalité
    rf"origines?\s+(?:ethnique|sociale|geographique|nationale|culturelle|{_NATIONALITY})s?",
    rf"origines?\s+{_OF_PERSON}|origine\s*:.*?|(?:son|ses)\s+origines?",
    rf"(?:candidate?|il|elle|est)\s+d'origine|(?:mere|pere|parents|famille)\s+{_NATIONALITY}",
    r"originaires?\s+d(?:e|es|u|')?.*?",
    r"(?:ethnic|national|his|her|their)\s+origins?|country\s+of\s+origin",
    r"races?(?!\s+conditions?)|racial(?:e|es|s)?|ethni(?:e|es|que|ques|city|c)",
    r"nationalite|nationality|citizenships?|ressortissante?s?",
    # Religion
    r"religions?|religious|religieu(?:x|se|ses)",
    r"musulmane?s?|muslims?|chretien(?:ne)?s?|jui(?:f|fs|ve|ves)|hindoue?s?|bouddhistes?|athe(?:e|es|ist|ists)",
    r"hijab|kippa|foulard|porte(?:r|nt)?\s+(?:le|un)\s+voile",
    # Santé et handicap
    r"(?:son|sa)\s+(?:etat\s+de\s+)?sante|(?:etat\s+de\s+)?sante\s+" + _OF_PERSON,
    r"(?:problemes?|ennuis|soucis|raisons?)\s+de\s+sante",
    r"(?:bonne|mauvaise|excellente)\s+sante|sante\s+(?:fragile|precaire)",
    r"(?:has|had|have|his|her|their)\s+(?:\w+\s+)?health(?!\s*-?\s*(?:check|care))|health\s+conditions?|in\s+(?:poor|good)\s+health",
    r"medical\s+(?:condition|history|leave)s?|(?:antecedents?|problemes?)\s+medica(?:l|ux)",
    r"son\s+(?:dossier|etat|suivi|traitement)\s+medical|(?:arret|conge)s?\s+maladie",
    r"handicaps?|handicapee?s?|fauteuil\s+roulant",
    r"(?:his|her|their|has|have|with)\s+(?:a\s+)?disabilit(?:y|ies)",
    r"(?:candidate|applicant|he|she)\s+is\s+disabled|disabled\s+(?:candidate|applicant|worker|person|veteran)s?",
    r"(?:est|etait|candidate|femme)\s+enceinte|enceinte\s+de\s+\w+\s+mois|grossesses?|pregnan(?:t|cy)",
    r"conges?\s+(?:de\s+)?(?:maternite|paternite|parental)",
    # Situation familiale (« marié » est traité avec les accents, plus bas)
    r"situations?\s+(?:familiales?|matrimoniales?|de\s+famille)|(?:marital|family)\s+status",
    r"etat\s+civil|celibataires?|veu(?:f|ve)s?|married|divorced|widowed",
    r"(?:he|she|candidate|applicant)(?:\s+is|'s)\s+single(?!-)|single\s+(?:mother|father|mum|mom|dad)s?",
    rf"(?:pere|mere|maman|papa)\s+(?:de\s+famille|de\s+{_CHILDREN}|d'une?\s+(?:enfant|fille|garcon|fils))",
    rf"(?:il|elle|candidate?)\s+a\s+{_CHILDREN}",
    # Orientation sexuelle, politique, syndicat
    r"orientations?\s+sexuelles?|sexual\s+orientations?",
    r"gays?|lesbiennes?|lesbians?|homosexuel(?:le)?s?|homosexualite|bisexuel(?:le)?s?|queer",
    r"(?:opinions?|convictions?|engagements?|militante?s?)\s+politiques?|political\s+(?:opinions?|affiliations?)",
    r"syndiquee?s?|(?:appartenance|engagement|activites?|mandat|deleguee?)\s+syndicale?s?",
    r"(?:membre|adherente?)\s+d'un\s+syndicat|trade\s+union|union\s+membership",
)

# Ici les accents changent le sens : « marié » et le prénom Marie, « né » et la
# négation « ne », « voilé » et la voile, « a 45 ans » et « remonte à 20 ans ».
_ACCENTED_PATTERNS = _compile(
    rf"(?:il|elle|candidate?)\s+a\s+{_AGE}",
    rf"a\s+{_AGE}(?=\s*(?:[.,;!?)\"]|$))",
    # L'âge isolé entre deux séparateurs : « Développeur, 27 ans ».
    rf"(?:(?<=[,(|\"–—])|(?<=[,|–—]\s)|^){_AGE}(?=\s*(?:[.,;|)\"–—]|$))",
    r"née?\s+le\s+\d.*?|née?\s+en\s+(?:\w+\s+)?(?:19|20)\d{2}",
    r"née?\s+(?:à|au|aux)\s+(?!partir|sein|cours|fil)\w+",
    r"mariée?s?|divorcée?s?|voilée?s?",
)

# Locutions professionnelles retirées avant l'évaluation.
_PROFESSIONAL_SAFE_PATTERNS = _compile(
    r"max[-_\s]age|moyen[-\s]age",
    # Accessibilité numérique : le handicap des utilisateurs, pas du candidat.
    r"(?:personnes|utilisateurs|usagers|publics|visiteurs|clients)\s+"
    r"(?:handicapee?s|(?:en\s+situation\s+de|avec\s+un|porteurs\s+d'un)\s+handicap)",
    r"accessibilite[^.;\"]{0,40}?\shandicap\w*",
    # Logiciels de mairie.
    r"(?:gestion|registres?|service|actes?)\s+(?:de\s+l'|d')etat\s+civil",
)


def contains_sensitive_content(text: str) -> bool:
    # Dans du JSON sérialisé, un saut de ligne s'écrit « \n » : sans ce
    # remplacement, le « n » se collerait au premier mot de la ligne.
    text = re.sub(r"\\[nrt]", " ", text or "")
    normalized = normalize_text(text)
    for safe_pattern in _PROFESSIONAL_SAFE_PATTERNS:
        normalized = safe_pattern.sub(" ", normalized)
    if any(pattern.search(normalized) for pattern in _SENSITIVE_PATTERNS):
        return True
    accented = _fold_case(text)
    return any(pattern.search(accented) for pattern in _ACCENTED_PATTERNS)
