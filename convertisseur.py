"""
convertisseur.py — Extraction PDF et structuration Markdown.
"""

from io import BytesIO
from pathlib import Path
import re
from typing import Dict, List, Optional, Tuple

import pdfplumber


def extract_raw_text(pdf_path: Path) -> str:
    """
    Extrait tout le texte d'un fichier PDF page par page.
    Gère les PDF multi-colonnes et les tableaux basiques.
    """
    full_text: List[str] = []

    with pdfplumber.open(str(pdf_path)) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            text = page.extract_text()
            if text:
                # Nettoie les sauts de ligne parasites dans les paragraphes
                cleaned = _clean_page_text(text)
                full_text.append(f"## Page {page_num}\n\n{cleaned}")

    return "\n\n".join(full_text)


def extract_raw_text_from_bytes(pdf_bytes: bytes) -> str:
    """
    Extrait le texte d'un PDF fourni en mémoire.
    Utile pour la fiche de poste uploadée dans l'interface.
    """
    full_text: List[str] = []

    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            text = page.extract_text()
            if text:
                cleaned = _clean_page_text(text)
                full_text.append(f"## Page {page_num}\n\n{cleaned}")

    return "\n\n".join(full_text)


def _clean_page_text(text: str) -> str:
    """
    Nettoie le texte extrait : fusionne les lignes coupées en milieu de phrase,
    supprime les espaces multiples, normalise les retours à la ligne.
    """
    # Supprime les traits d'union en fin de ligne (coupure de mot)
    text = re.sub(r'(\w)-\n(\w)', r'\1\2', text)

    # Fusionne les lignes qui ne se terminent pas par une ponctuation de fin
    lines = text.split('\n')
    cleaned: List[str] = []
    buffer = ''

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if buffer:
                cleaned.append(buffer)
                buffer = ''
            cleaned.append('')
            continue

        # Les titres de section (lignes courtes en majuscules ou mots-clés
        # connus) restent isolés : les fusionner ferait disparaître la
        # structure du CV.
        if _looks_like_header(stripped) or _section_title(stripped):
            if buffer:
                cleaned.append(buffer)
                buffer = ''
            cleaned.append(stripped)
            continue

        # Si la ligne précédente ne finit pas par une ponctuation terminale
        # ou un deux-points, on fusionne
        if buffer:
            if buffer[-1] in '.!?…:;,—-':
                cleaned.append(buffer)
                buffer = stripped
            else:
                buffer += ' ' + stripped
        else:
            buffer = stripped

    if buffer:
        cleaned.append(buffer)

    return '\n'.join(cleaned)


def _looks_like_header(line: str, max_length: int = 60) -> bool:
    """
    Vrai si la ligne ressemble à un titre de section de CV :
    courte et essentiellement en majuscules (ex. « EXPÉRIENCE PROFESSIONNELLE »).
    """
    if len(line) > max_length:
        return False
    letters = [ch for ch in line if ch.isalpha()]
    if len(letters) < 3:
        return False
    upper_ratio = sum(1 for ch in letters if ch.isupper()) / len(letters)
    return upper_ratio >= 0.8


def convert_to_markdown(raw_text: str, filename: str) -> Dict[str, str]:
    """
    Transforme le texte brut en Markdown structuré avec :
      - Un titre de niveau 1 (nom du fichier)
      - Des sections identifiées automatiquement
      - Des listes à puces pour les énumérations

    Retourne un dict avec la clé 'markdown'.
    """
    md_lines: List[str] = []
    clean_name = Path(filename).stem.replace('_', ' ').replace('-', ' ').title()
    md_lines.append(f"# CV — {clean_name}\n")

    sections_found = _identify_sections(raw_text)

    if sections_found:
        for section_title, section_body in sections_found:
            md_lines.append(f"## {section_title}\n")
            md_lines.append(f"{section_body}\n")
    else:
        # Pas de sections détectées : on met tout en bloc
        md_lines.append(raw_text)

    return {
        "markdown": "\n".join(md_lines),
        "filename": filename,
    }


# Titres de section reconnus (français + anglais). Classes [ÉE], [ÈE]… :
# l'extraction PDF perd souvent les accents. « Licence » et « Diplôme » au
# singulier n'y figurent pas : ce sont des diplômes précis, pas des titres.
_SECTION_TITLES = [
    (re.compile(rf'(?:{keywords})(?!\w)', re.IGNORECASE), display_name)
    for keywords, display_name in [
        (r'EXP[ÉE]RIENCES?(?:\s+PRO\w*)?|EMPLOIS?|WORK EXPERIENCE|PROFESSIONAL EXPERIENCE|EMPLOYMENT|PARCOURS PROFESSIONNEL|CARRI[ÈE]RE',
         'Expérience Professionnelle'),
        (r'FORMATIONS?|[ÉE]DUCATION|DIPL[ÔO]MES|DIPLOMAS|STUDIES|ACADEMIC|PARCOURS ACAD[ÉE]MIQUE|CURSUS|SCOLARIT[ÉE]',
         'Formation'),
        (r'COMP[ÉE]TENCES?|SKILLS|COMPETENCIES|SAVOIR-FAIRE|TECHNIQUES|TECHNICAL SKILLS|HARD SKILLS|LANGAGES|INFORMATIQUE|OUTILS|TECHNOLOGIES|STACK TECHNIQUE',
         'Compétences Techniques'),
        (r'LANGUES?|LANGUAGES',
         'Langues'),
        (r'SOFT SKILLS|QUALIT[ÉE]S|QUALITIES|APTITUDES|COMP[ÉE]TENCES COMPORTEMENTALES|PERSONAL SKILLS|ATOUTS|SAVOIR-[ÊE]TRE|INTERPERSONAL',
         'Soft Skills'),
        (r'CENTRES? D[’\']INT[ÉE]R[ÊE]TS?|LOISIRS|HOBBIES|INTERESTS|PASSIONS|ACTIVIT[ÉE]S|EXTRA-CURRICULAR|B[ÉE]N[ÉE]VOLAT|VOLUNTEER',
         'Centres d\'Intérêt'),
        (r'PROJETS?|PROJECTS|R[ÉE]ALISATIONS?|ACHIEVEMENTS|PORTFOLIO',
         'Projets'),
        (r'PROFILE?|R[ÉE]SUM[ÉE]|SUMMARY|OBJECTIF|OBJECTIVE|[ÀA] PROPOS|ABOUT ME|PR[ÉE]SENTATION|INTRODUCTION',
         'Profil'),
        (r'CERTIFICATIONS?|CERTIFICATES|HABILITATIONS?',
         'Certifications'),
    ]
]

# Ce qui peut compléter un titre écrit en minuscules : « Formation académique »,
# « Langues et loisirs ». Tout autre mot indique une phrase du CV.
_TITLE_ENDING = re.compile(
    r"(?:[\s&/,:—–-]|(?:et|and|cl[ée]s?|key|professionnel\w*|professional|acad[ée]mi\w*"
    r"|universitaires?|scolaires?|personnel\w*|techni\w+|informatiques?|linguistiques?"
    r"|principa\w+|transversa\w+|humaines?|m[ée]tiers?|obtenue?s|r[ée]alis[ée]e?s"
    r"|[ée]trang[èe]res|stages?|dipl[ôo]mes?|formations?|certifications?|langues?"
    r"|loisirs|projets?|outils|exp[ée]riences?|comp[ée]tences?|background|history)(?!\w))*",
    re.IGNORECASE,
)


def _section_title(line: str, max_length: int = 60) -> Optional[Tuple[str, bool]]:
    """
    Si la ligne est un titre de section, retourne (nom de la section, vrai si la
    ligne contient plus que le mot-clé). Sinon, retourne None.

    « Formation », « COMPÉTENCES CLÉS » et « LANGUES : ARABE, FRANÇAIS » sont des
    titres. « Formation des utilisateurs à l'outil » et « Technologies : React »
    sont du contenu, même si elles commencent par un mot-clé.
    """
    line = line.strip()
    if len(line) > max_length or not line[:1].isupper():
        return None
    candidates = [
        (match.end(), display_name)
        for pattern, display_name in _SECTION_TITLES
        if (match := pattern.match(line))
    ]
    if not candidates:
        return None
    end, display_name = max(candidates)  # le mot-clé le plus long est le plus précis
    rest = line[end:]
    if not (_looks_like_header(line.split(':')[0]) or _TITLE_ENDING.fullmatch(rest)):
        return None
    return display_name, any(ch.isalnum() for ch in rest)


def _identify_sections(text: str) -> List[tuple]:
    """
    Découpe un CV selon ses titres de section, sans perdre de texte.
    Retourne une liste de tuples (titre_section, contenu_section), vide si
    aucun titre n'est reconnu.
    """
    # Ce qui précède le premier titre : nom, poste, coordonnées.
    sections: List[Tuple[str, List[str]]] = [('En-tête', [])]

    for line in text.split('\n'):
        if re.fullmatch(r'## Page \d+', line.strip()):
            continue
        title = _section_title(line)
        if title is None:
            sections[-1][1].append(line)
            continue
        display_name, has_more_text = title
        # La ligne du titre est gardée dès qu'elle dit plus que le mot-clé.
        sections.append((display_name, [line] if has_more_text else []))

    if len(sections) == 1:
        return []

    found: List[tuple] = []
    for display_name, lines in sections:
        body = re.sub(r'^[\s:—\-–]+', '', '\n'.join(lines).strip())
        if body:
            found.append((display_name, body))
    return found


def process_cv_pdf(file_path: str) -> Dict[str, str]:
    """
    Point d'entrée unique : prend un chemin de PDF,
    retourne le Markdown structuré et le nom de fichier.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {file_path}")

    if path.suffix.lower() != '.pdf':
        raise ValueError(f"Format non supporté : {path.suffix}. Seuls les PDF sont acceptés.")

    raw = extract_raw_text(path)
    result = convert_to_markdown(raw, path.name)

    return result


def process_job_pdf_bytes(pdf_bytes: bytes, filename: str = "fiche_de_poste.pdf") -> Dict[str, str]:
    """
    Convertit une fiche de poste PDF en texte exploitable.
    """
    raw = extract_raw_text_from_bytes(pdf_bytes)
    return {
        "text": raw.strip(),
        "filename": filename,
    }
