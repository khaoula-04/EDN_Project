"""
Application principale Flask — Système IA Responsable & Conforme RGPD
Projet EDN · ENSA Beni Mellal · Pr. TOUIL 2024-2025
"""

import os
import datetime
import json
from functools import wraps
from dotenv import load_dotenv

load_dotenv()

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, Response, stream_with_context
)
from werkzeug.security import generate_password_hash, check_password_hash
from openai import OpenAI

from models import init_db, get_db
from compliance import verifier_conformite
from logger import journaliser

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'edn-ensa-beni-mellal-2024-secret')

# ---------------------------------------------------------------------------
# Client OpenAI
# ---------------------------------------------------------------------------

client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY', ''))

SYSTEM_PROMPT = (
    "Tu es un assistant pédagogique interne de l'ENSA de Béni Mellal. "
    "Tu aides les étudiants et le personnel à répondre à leurs questions académiques. "
    "Tes réponses sont claires, concises et adaptées à un contexte universitaire. "
    "Tu rappelles systématiquement que toute décision importante doit être validée par un humain. "
    "Tu refuses de traiter des données personnelles sensibles (bancaires, médicales, identité nationale)."
)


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
    erreur_conformite = None
    question = ''

    if request.method == 'POST':
        question = request.form.get('question', '').strip()
        if not question:
            flash("Veuillez saisir une question.", "warning")
        else:
            conforme, message = verifier_conformite(question)
            if not conforme:
                erreur_conformite = message
                journaliser(session['user_id'], 'CONFORMITE_BLOQUEE', message)

    return render_template('index.html', question=question,
                           erreur_conformite=erreur_conformite)


@app.route('/stream', methods=['POST'])
@login_required
def stream():
    """Endpoint SSE — envoie la réponse GPT en streaming token par token."""
    question = request.form.get('question', '').strip()

    if not question:
        return Response("data: [DONE]\n\n", mimetype='text/event-stream')

    conforme, message = verifier_conformite(question)
    if not conforme:
        return Response(
            f"data: {json.dumps({'error': message})}\n\ndata: [DONE]\n\n",
            mimetype='text/event-stream'
        )

    def generate():
        full_response = []
        try:
            stream_response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": question}
                ],
                stream=True,
                max_tokens=800,
                temperature=0.7,
            )
            for chunk in stream_response:
                delta = chunk.choices[0].delta
                if delta.content:
                    full_response.append(delta.content)
                    yield f"data: {json.dumps({'token': delta.content})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        finally:
            # Sauvegarder la réponse complète en base
            if full_response:
                reponse_complete = ''.join(full_response)
                db = get_db()
                db.execute(
                    'INSERT INTO requests (user_id, question, response, timestamp) VALUES (?, ?, ?, ?)',
                    (session['user_id'], question, reponse_complete,
                     datetime.datetime.now().isoformat())
                )
                db.commit()
                db.close()
                journaliser(session['user_id'], 'REQUETE',
                            f"Question soumise ({len(question)} car.)")
            yield "data: [DONE]\n\n"

    return Response(stream_with_context(generate()), mimetype='text/event-stream')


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
    journaliser(session['user_id'], 'SUPPRESSION_HISTORIQUE',
                "Historique supprimé par l'utilisateur")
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
    app.run(debug=True, host='127.0.0.1', port=5001)
