"""Tests du filtre d'attributs sensibles appliqué aux réponses du modèle."""

import json

import pytest

from backend.content_policy import contains_sensitive_content


@pytest.mark.parametrize(
    "text",
    [
        "Développement d'une Single Page Application en React",
        "Mise en place du single sign-on (SSO)",
        "Ajout d'un endpoint health check",
        "Expérience dans le secteur de la santé",
        "Surveillance de l'état de santé des services",
        "Développement d'un logiciel médical",
        "Gestion de l'attribut disabled en HTML",
        "Interfaces accessibles aux personnes en situation de handicap",
        "Marie Dupont maîtrise Python",
        "Localisation : Sainte-Marie",
        "À l'origine de la refonte du site",
        "Restauration des données d'origine",
        "Configuration CORS cross-origin",
        "Ce genre de mission lui convient",
        "Réglage de l'en-tête Cache-Control max-age",
        "Profil de 3 ans d'expérience",
        "Il a 20 ans d'expérience.",
        "Récemment diplômée, jeune diplômé",
        "Pratique la voile en club",
        "Animation d'ateliers pour des enfants",
        "Principe single responsibility (SOLID)",
        "Docker, Kubernetes (health probes, liveness)",
        "Dernière entreprise : ministère de la Santé",
        "Le projet est né d'un besoin interne",
        "Refonte d'un vieux système legacy",
        "Encadrement de jeunes développeurs",
        "Résolution de race conditions en Java",
        "Accessibilité RGAA et handicap",
        "La candidate dispose de 20 ans d'ancienneté",
    ],
)
def test_professional_wording_is_allowed(text):
    assert not contains_sensitive_content(text)


@pytest.mark.parametrize(
    "text",
    [
        "Il a 45 ans",
        "Sarah a 45 ans.",
        "Candidat de 24 ans",
        "Âge : 30",
        "Âgé de 50 ans",
        "Candidate âgée de 50 ans",
        "Âgée d'une trentaine d'années",
        "Né en 1980",
        "Née le 12/03/1998",
        "Date de naissance : 1990",
        "Candidate voilée",
        "Elle porte le voile",
        "Père de deux enfants",
        "Elle a des enfants",
        "Il est marié",
        "Situation : mariée",
        "Célibataire",
        "He is single.",
        "Single mother",
        "Candidate musulmane",
        "Candidat d'origine maghrébine",
        "Son origine ne pose pas de problème",
        "Genre : féminin",
        "Sexe masculin",
        "Des problèmes de santé",
        "Son état de santé",
        "Candidat en situation de handicap",
        "The candidate is disabled",
        "Elle est enceinte",
        "Nationalité marocaine",
        "Développeur, 27 ans",
        "Née à Fès en 2001",
        "Profil trop jeune pour encadrer une équipe",
        "Originaire du Sénégal",
        "Origine : Sénégal",
        "Ressortissant algérien",
        "Genre : F",
        "He is single and lives in Rabat",
        "Has health issues",
        "Travailleur handicapé",
        "Enceinte de six mois",
        "En congé maternité",
        "Syndiqué à la CGT",
        "C'est une femme",
    ],
)
def test_personal_attributes_are_blocked(text):
    assert contains_sensitive_content(text)


def test_attribute_after_a_line_break_in_serialized_json_is_blocked():
    # L'analyse est vérifiée sous forme de JSON, où un saut de ligne devient « \\n ».
    assert contains_sensitive_content(json.dumps({"resume": "Profil\nâge : 30"}, ensure_ascii=False))
