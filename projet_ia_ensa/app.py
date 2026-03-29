"""
Application principale Flask — Système IA Responsable & Conforme RGPD
Projet EDN · ENSA Beni Mellal · Pr. TOUIL 2024-2025
"""

import os
import datetime
import random
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash

from models import init_db, get_db
from compliance import verifier_conformite
from logger import journaliser

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'edn-ensa-beni-mellal-2024-secret')

# ---------------------------------------------------------------------------
# Réponses simulées (logique simple — sans LLM externe)
# ---------------------------------------------------------------------------

REPONSES_SIMPLES = [
    "Votre demande a bien été reçue. Après analyse, voici une réponse synthétique : {question}. "
    "Notez que ce système est un prototype pédagogique — toute décision importante doit être validée par un humain.",

    "Analyse effectuée. Résumé : votre question porte sur « {question} ». "
    "Ce système IA propose des éléments de réponse à titre indicatif uniquement.",

    "Traitement de votre demande : {question}. "
    "Résultat généré automatiquement — une supervision humaine est recommandée avant toute utilisation critique.",
]

COMPLEMENTS = [
    " Des recherches complémentaires sont conseillées.",
    " Consultez un expert pour une validation approfondie.",
    " Ce résultat est fourni à titre d'orientation pédagogique.",
]


def generer_reponse(question: str) -> str:
    """Génère une réponse simulée (prototype sans IA externe)."""
    template = random.choice(REPONSES_SIMPLES)
    complement = random.choice(COMPLEMENTS)
    return template.format(question=question[:120]) + complement


# ---------------------------------------------------------------------------
# Décorateur d'authentification
# ---------------------------------------------------------------------------

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash("Veuillez vous connecter pour accéder à cette page.", "warning")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route('/')
def accueil():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash("Nom d'utilisateur et mot de passe requis.", "danger")
            return render_template('login.html')

        db = get_db()
        user = db.execute(
            'SELECT * FROM users WHERE username = ?', (username,)
        ).fetchone()
        db.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            journaliser(user['id'], 'LOGIN', f"Connexion réussie : {username}")
            flash(f"Bienvenue, {username} !", "success")
            return redirect(url_for('index'))
        else:
            journaliser(None, 'LOGIN_FAILED', f"Tentative échouée pour : {username}")
            flash("Identifiants incorrects.", "danger")

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email    = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm', '')

        if not username or not email or not password:
            flash("Tous les champs sont obligatoires.", "danger")
            return render_template('register.html')

        if password != confirm:
            flash("Les mots de passe ne correspondent pas.", "danger")
            return render_template('register.html')

        if len(password) < 8:
            flash("Le mot de passe doit contenir au moins 8 caractères.", "danger")
            return render_template('register.html')

        hashed = generate_password_hash(password)
        db = get_db()
        try:
            db.execute(
                'INSERT INTO users (username, email, password, created_at) VALUES (?, ?, ?, ?)',
                (username, email, hashed, datetime.datetime.now().isoformat())
            )
            db.commit()
            journaliser(None, 'REGISTER', f"Nouvel utilisateur : {username}")
            flash("Compte créé avec succès. Connectez-vous.", "success")
            return redirect(url_for('login'))
        except Exception:
            flash("Ce nom d'utilisateur ou cet email est déjà utilisé.", "danger")
        finally:
            db.close()

    return render_template('register.html')


@app.route('/logout')
@login_required
def logout():
    user_id = session.get('user_id')
    username = session.get('username')
    journaliser(user_id, 'LOGOUT', f"Déconnexion : {username}")
    session.clear()
    flash("Vous avez été déconnecté.", "info")
    return redirect(url_for('login'))


@app.route('/index', methods=['GET', 'POST'])
@login_required
def index():
    reponse = None
    question = ''
    erreur_conformite = None

    if request.method == 'POST':
        question = request.form.get('question', '').strip()

        if not question:
            flash("Veuillez saisir une question.", "warning")
        else:
            conforme, message = verifier_conformite(question)
            if not conforme:
                erreur_conformite = message
                journaliser(session['user_id'], 'CONFORMITE_BLOQUEE', message)
            else:
                reponse = generer_reponse(question)
                db = get_db()
                db.execute(
                    'INSERT INTO requests (user_id, question, response, timestamp) VALUES (?, ?, ?, ?)',
                    (session['user_id'], question, reponse, datetime.datetime.now().isoformat())
                )
                db.commit()
                db.close()
                journaliser(session['user_id'], 'REQUETE', f"Question soumise ({len(question)} car.)")

    return render_template('index.html', reponse=reponse, question=question,
                           erreur_conformite=erreur_conformite)


@app.route('/history')
@login_required
def history():
    db = get_db()
    requetes = db.execute(
        'SELECT * FROM requests WHERE user_id = ? ORDER BY timestamp DESC',
        (session['user_id'],)
    ).fetchall()
    db.close()
    journaliser(session['user_id'], 'HISTORIQUE', "Consultation historique")
    return render_template('history.html', requetes=requetes)


@app.route('/delete_history', methods=['POST'])
@login_required
def delete_history():
    db = get_db()
    db.execute('DELETE FROM requests WHERE user_id = ?', (session['user_id'],))
    db.commit()
    db.close()
    journaliser(session['user_id'], 'SUPPRESSION_HISTORIQUE', "Historique supprimé par l'utilisateur")
    flash("Votre historique a été supprimé (droit à l'effacement RGPD).", "success")
    return redirect(url_for('history'))


@app.route('/delete_account', methods=['POST'])
@login_required
def delete_account():
    user_id = session['user_id']
    db = get_db()
    db.execute('DELETE FROM requests WHERE user_id = ?', (user_id,))
    db.execute('DELETE FROM users WHERE id = ?', (user_id,))
    db.commit()
    db.close()
    journaliser(user_id, 'SUPPRESSION_COMPTE', "Compte supprimé par l'utilisateur")
    session.clear()
    flash("Votre compte et toutes vos données ont été supprimés.", "info")
    return redirect(url_for('login'))


@app.route('/policy')
def policy():
    return render_template('policy.html')


@app.route('/profile')
@login_required
def profile():
    db = get_db()
    user = db.execute('SELECT id, username, email, created_at FROM users WHERE id = ?',
                      (session['user_id'],)).fetchone()
    nb_requetes = db.execute('SELECT COUNT(*) FROM requests WHERE user_id = ?',
                             (session['user_id'],)).fetchone()[0]
    db.close()
    return render_template('profile.html', user=user, nb_requetes=nb_requetes)


# ---------------------------------------------------------------------------
# Démarrage
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='127.0.0.1', port=5000)
