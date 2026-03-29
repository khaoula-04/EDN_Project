# Système IA Responsable & Conforme au RGPD

**Projet EDN — Module Éthique et Droit du Numérique**
ENSA de Béni Mellal · Université Sultan Moulay Slimane · Pr. TOUIL · 2024–2025

---

## Présentation

Application web Flask permettant aux utilisateurs internes (étudiants et personnel ENSA) de soumettre des demandes textuelles et d'obtenir des réponses générées automatiquement, tout en respectant les exigences de conformité RGPD et les principes de gouvernance éthique de l'IA.

---

## Fonctionnalités

| Fonctionnalité | Description | Priorité |
|---|---|---|
| Authentification | Login/logout avec hachage du mot de passe (werkzeug PBKDF2) | OBLIGATOIRE |
| Formulaire de requête | Saisie de question, réponse IA affichée | OBLIGATOIRE |
| Historique | Affichage des requêtes et réponses de l'utilisateur | OBLIGATOIRE |
| Journalisation | Log horodaté de chaque action (user, action, timestamp) | OBLIGATOIRE |
| Filtre de conformité | Blocage si données sensibles détectées dans le texte | OBLIGATOIRE |
| Politique d'utilisation | Page dédiée expliquant règles, limites et droits RGPD | OBLIGATOIRE |
| Droits RGPD | Accès, rectification, effacement, opposition | OBLIGATOIRE |
| Suppression des données | Suppression de l'historique et du compte | RECOMMANDÉ |
| Bandeau de transparence | Avertissement IA visible sur toutes les pages | OBLIGATOIRE |

---

## Structure du projet

```
projet_ia_ensa/
├── app.py              # Application Flask principale (routes, logique)
├── models.py           # Initialisation SQLite (users, requests, logs)
├── compliance.py       # Filtre de conformité RGPD (données sensibles)
├── logger.py           # Module de journalisation horodatée
├── requirements.txt    # Dépendances Python
├── templates/
│   ├── base.html       # Template de base (bandeau transparence + navbar)
│   ├── login.html      # Page de connexion
│   ├── register.html   # Page d'inscription avec consentement RGPD
│   ├── index.html      # Accueil + formulaire de requête
│   ├── history.html    # Historique des demandes
│   ├── profile.html    # Gestion du compte + droits RGPD
│   └── policy.html     # Politique d'utilisation complète
└── static/
    └── style.css       # Feuille de style (thème ENSA)
```

---

## Installation et démarrage

### Prérequis
- Python 3.10+
- pip

### Étapes

```bash
# 1. Cloner / accéder au répertoire du projet
cd projet_ia_ensa

# 2. Créer un environnement virtuel (recommandé)
python -m venv venv
source venv/bin/activate      # Linux / macOS
venv\Scripts\activate         # Windows

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Lancer l'application
python app.py

# 5. Ouvrir dans le navigateur
# → http://127.0.0.1:5000
```

---

## Conformité RGPD — Principes appliqués

| Principe RGPD | Implémentation |
|---|---|
| Licéité | Base légale : mission de service public (Art. 6.1.e) + consentement (Art. 6.1.a) |
| Minimisation | Seuls username, email, requêtes collectés |
| Transparence | Bandeau visible sur toutes les pages + politique d'utilisation |
| Sécurité | Mots de passe hachés, requêtes paramétrées (anti-injection SQL) |
| Responsabilité | Journalisation complète, rôles définis, DPO désigné |
| Droits des personnes | Accès, effacement, opposition implémentés dans l'interface |

---

## Droits RGPD disponibles dans l'interface

- **Art. 15 — Droit d'accès** : consultation de l'historique dans *Mon compte*
- **Art. 16 — Droit de rectification** : contact DPO via email
- **Art. 17 — Droit à l'effacement** : bouton *Supprimer mon historique* et *Supprimer mon compte*
- **Art. 21 — Droit d'opposition** : contact DPO via email
- **Art. 22 — Décision automatisée** : avertissement systématique + validation humaine obligatoire

---

## Filtre de conformité

Le module `compliance.py` bloque automatiquement toute requête contenant des données sensibles :

```python
from compliance import verifier_conformite

conforme, message = verifier_conformite("Mon numéro de carte est 1234")
# → (False, "Donnée sensible détectée : « numéro de carte »...")

conforme, message = verifier_conformite("Expliquez le RGPD")
# → (True, 'OK')
```

**Mots-clés surveillés :** numéro de carte, mot de passe, numéro national, carte bancaire, IBAN, données médicales, dossier médical, etc.

---

## Journalisation

Chaque action utilisateur est enregistrée dans la table `logs` :

```
LOGIN           → Connexion réussie
LOGIN_FAILED    → Tentative de connexion échouée
LOGOUT          → Déconnexion
REGISTER        → Création de compte
REQUETE         → Soumission d'une question
CONFORMITE_BLOQUEE → Requête bloquée (données sensibles)
HISTORIQUE      → Consultation de l'historique
SUPPRESSION_HISTORIQUE → Suppression de l'historique
SUPPRESSION_COMPTE     → Suppression du compte
```

Consulter les logs SQLite :
```bash
sqlite3 database.db 'SELECT * FROM logs ORDER BY timestamp DESC LIMIT 20'
```

---

## Sécurité

- Mots de passe hachés avec `werkzeug.security` (PBKDF2-SHA256)
- Requêtes SQL paramétrées (protection injection SQL)
- Isolation des données par utilisateur (chaque utilisateur voit uniquement ses données)
- Aucune donnée sensible stockée en base
- Sessions Flask sécurisées par clé secrète

---

## Gouvernance éthique

| Acteur | Rôle |
|---|---|
| Responsable de traitement | ENSA de Béni Mellal |
| DPO | dpo@ensa.ac.ma |
| Sous-traitant | Équipe technique projet |
| Utilisateur final | Étudiants et personnel ENSA |

**Supervision humaine :** Avertissement systématique sur les limites de l'IA. Toute décision importante doit être validée par un humain (AI Act Art. 14).

---

## Références réglementaires

| Texte | Articles clés |
|---|---|
| RGPD | Art. 5 (principes), Art. 13-14 (transparence), Art. 25 (Privacy by Design), Art. 35 (AIPD) |
| AI Act européen | Art. 9 (gestion des risques), Art. 13 (transparence), Art. 14 (supervision humaine) |
| ISO/IEC 27001 | Confidentialité, Intégrité, Disponibilité |
| NIST AI RMF | Identifier → Évaluer → Atténuer → Suivre |

---

## Livrables du projet

- [x] Prototype Flask fonctionnel
- [ ] Document d'analyse juridique (10–15 pages)
- [ ] Cartographie des risques (matrice P×G)
- [ ] Cadre de gouvernance IA
- [ ] Politique d'utilisation du système
- [ ] Présentation (15 min)

---

*Projet réalisé dans le cadre du module Éthique et Droit du Numérique — ENSA Beni Mellal 2024–2025*
