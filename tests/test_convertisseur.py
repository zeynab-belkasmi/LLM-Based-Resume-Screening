"""Tests du convertisseur PDF → Markdown (parties pur-texte)."""

import pytest

import convertisseur


def test_clean_page_text_merges_wrapped_lines():
    text = "Développeur backend au sein\nd'une équipe agile."
    cleaned = convertisseur._clean_page_text(text)
    assert "au sein d'une équipe agile." in cleaned


def test_clean_page_text_repairs_hyphenated_words():
    assert "développement" in convertisseur._clean_page_text("dévelop-\npement web")


def test_clean_page_text_preserves_uppercase_section_headers():
    text = "Sarah Martin\nFORMATION\nMaster IA - CentraleSupelec\nCOMPÉTENCES\nPython, SQL"
    cleaned = convertisseur._clean_page_text(text)
    assert "FORMATION" in cleaned.splitlines()
    assert "COMPÉTENCES" in cleaned.splitlines()


def test_clean_page_text_keeps_breaks_after_punctuation():
    cleaned = convertisseur._clean_page_text("Première phrase.\nDeuxième phrase.")
    assert cleaned.splitlines() == ["Première phrase.", "Deuxième phrase."]


def test_identify_sections_finds_standard_headers():
    text = (
        "FORMATION\nMaster Informatique, 2021\n"
        "EXPÉRIENCE PROFESSIONNELLE\nData Analyst chez ACME\n"
        "COMPÉTENCES\nPython, SQL"
    )
    sections = dict(convertisseur._identify_sections(text))
    assert "Formation" in sections
    assert "Expérience Professionnelle" in sections
    assert "Master Informatique" in sections["Formation"]


def test_convert_to_markdown_structure():
    raw = "FORMATION\nMaster Informatique\nCOMPÉTENCES\nPython, SQL"
    result = convertisseur.convert_to_markdown(raw, "jean_dupont-cv.pdf")
    markdown = result["markdown"]
    assert markdown.startswith("# CV — Jean Dupont Cv")
    assert "## Formation" in markdown
    assert result["filename"] == "jean_dupont-cv.pdf"


def test_convert_to_markdown_without_sections_keeps_raw_text():
    raw = "Texte libre sans aucun en-tête reconnu ici même"
    result = convertisseur.convert_to_markdown(raw, "cv.pdf")
    assert raw in result["markdown"]


def test_process_cv_pdf_rejects_missing_file():
    with pytest.raises(FileNotFoundError):
        convertisseur.process_cv_pdf("introuvable_9999.pdf")


def test_process_cv_pdf_rejects_non_pdf(tmp_path):
    txt = tmp_path / "cv.txt"
    txt.write_text("pas un pdf", encoding="utf-8")
    with pytest.raises(ValueError):
        convertisseur.process_cv_pdf(str(txt))


CV_AVEC_EN_TETE = (
    "## Page 1\n\n"
    "Sarah Martin\n"
    "Développeuse Full-Stack\n"
    "sarah.martin@example.com | 0600000000 | Rabat.\n"
    "FORMATION\n"
    "Diplôme d'ingénieur, 2025.\n"
    "Licence en Informatique, 2022.\n"
    "COMPÉTENCES\n"
    "Python, SQL"
)


def test_convert_to_markdown_keeps_the_cv_header():
    markdown = convertisseur.convert_to_markdown(CV_AVEC_EN_TETE, "cv.pdf")["markdown"]
    for expected in (
        "Sarah Martin",
        "Développeuse Full-Stack",
        "sarah.martin@example.com",
        "0600000000",
        "Rabat",
    ):
        assert expected in markdown


def test_degrees_stay_in_education_section():
    sections = dict(convertisseur._identify_sections(CV_AVEC_EN_TETE))
    assert "Diplôme d'ingénieur, 2025." in sections["Formation"]
    assert "Licence en Informatique, 2022." in sections["Formation"]
    assert "Certifications" not in sections


@pytest.mark.parametrize(
    "line",
    [
        "LANGUES : ARABE, FRANÇAIS",
        "OUTILS : SQL, AWS, GIT",
        "Projet Alpha, application mobile",
        "COMPÉTENCES CLÉS",
    ],
)
def test_text_on_a_title_line_is_never_lost(line):
    markdown = convertisseur.convert_to_markdown(f"{line}\nDétail.", "cv.pdf")["markdown"]
    assert line in markdown
    assert "Détail." in markdown


def test_sentences_starting_with_a_keyword_do_not_open_a_section():
    text = (
        "EXPÉRIENCE\n"
        "Formation des utilisateurs à l'outil.\n"
        "Présentation des résultats au client.\n"
        "Technologies : React, Node."
    )
    sections = convertisseur._identify_sections(text)
    assert [title for title, _ in sections] == ["Expérience Professionnelle"]


def test_mixed_case_titles_are_detected_after_cleaning():
    text = "Sara Exemple\nFormation académique\nMaster IA\nLangues\nArabe, français"
    sections = dict(convertisseur._identify_sections(convertisseur._clean_page_text(text)))
    assert sections["En-tête"] == "Sara Exemple"
    assert "Master IA" in sections["Formation"]
    assert sections["Langues"] == "Arabe, français"


def test_page_break_does_not_split_a_section():
    text = "## Page 1\n\nEXPÉRIENCE\nStage chez ACME.\n\n## Page 2\n\nSuite du stage."
    sections = dict(convertisseur._identify_sections(text))
    assert "Suite du stage." in sections["Expérience Professionnelle"]
    assert "## Page" not in sections["Expérience Professionnelle"]
