"""
Module de conformité RGPD — Filtrage des données sensibles
Projet EDN · ENSA Beni Mellal · Pr. TOUIL 2024-2025
"""

MOTS_SENSIBLES = [
    'numéro de carte',
    'mot de passe',
    'numéro national',
    'adresse complète',
    'données médicales',
    'carte bancaire',
    'numéro de sécurité sociale',
    'code secret',
    'identifiant bancaire',
    'iban',
    'coordonnées bancaires',
    'dossier médical',
    'bilan de santé',
    'numéro cin',
    'passport',
    'numéro passeport',
]


def verifier_conformite(texte: str) -> tuple[bool, str]:
    """
    Vérifie si le texte contient des données sensibles.

    Returns:
        (True, 'OK') si conforme
        (False, message d'erreur) si données sensibles détectées
    """
    texte_lower = texte.lower()
    for mot in MOTS_SENSIBLES:
        if mot in texte_lower:
            return False, f"Donnée sensible détectée : « {mot} ». Veuillez reformuler votre demande sans inclure de données personnelles sensibles."
    return True, 'OK'
