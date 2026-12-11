# Portail d'accès — version Django (MSAL, client confidentiel Entra ID)

Prérequis : Python 3.10 ou plus.

## Ce que cette version apporte
- **Espaces et accès gérés dans une interface web** (`/gestion/`) : vous ajoutez un client, son site SharePoint et le rôle Entra ID associé, sans toucher au code. La liste est lue à chaque visite : un changement est immédiat.
- **Sessions en base de données** : le navigateur ne reçoit qu'un identifiant, jamais le nom, les rôles ni les sites.
- **Journal des connexions** (date, e-mail, adresse IP, résultat), consultable dans l'administration, avec une commande de purge.
- Authentification par MSAL : PKCE, `state`, `nonce` et signature du jeton d'identité vérifiés par la bibliothèque.

## 1. Entra ID
Si vous avez déjà testé la version Flask, **rien à changer** : les mêmes URI de redirection conviennent.
1. **Authentification** > plateforme **Web** : URI de redirection `http://localhost:8000/callback` et `http://localhost:8000/` (retour après déconnexion). En production : les mêmes en `https://...`.
2. **Certificats et secrets** : un secret client ; copiez sa **Valeur** dans `.env`.
3. **Autorisations d'API** : `User.Read` et, si `MODE=graph`, `Sites.Read.All` (déléguée, consentie).
4. **Affectation requise = Oui**, et attribuez à chaque utilisateur ou groupe son **rôle d'application** (ex. `client-a`).

## 2. Installer et lancer
```
python -m venv .venv
.venv\Scripts\activate          (Windows)   |   source .venv/bin/activate   (Linux, macOS)
pip install -r requirements.txt
copy .env.example .env          (Windows)   |   cp .env.example .env
```
Dans `.env` : renseignez `CLIENT_SECRET` et `APP_SECRET` (`python -c "import secrets;print(secrets.token_hex(32))"`). Puis :
```
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 8000
```
- Portail : http://localhost:8000 (et non 127.0.0.1)
- Administration : http://localhost:8000/gestion/ (changez `ADMIN_URL` dans `.env`)

## 3. Déclarer les espaces (mode `base`, par défaut)
Administration > **Espaces clients** > Ajouter : nom, description, adresse `https://...sharepoint.com/sites/...`, et la **valeur exacte du rôle** Entra (`client-a`). Plusieurs espaces peuvent partager un rôle. Un utilisateur dont le jeton contient ce rôle voit l'espace ; s'il n'en a qu'un, il y est redirigé directement.
Avec `MODE=graph`, le portail lit à la place les sites que l'utilisateur peut ouvrir chez Microsoft (filtre `PREFIXE_URL`).

## 4. Tests
`python manage.py test portal` (16 tests, sans appel réseau).

## 5. Production
- `python manage.py collectstatic --noinput`, puis `gunicorn config.wsgi -b 127.0.0.1:8000` derrière nginx ou IIS en HTTPS.
- `.env` : `BASE_URL=https://...`, `DEBUG=0`, `PROXY=1` (proxy HTTPS), `SSL_REDIRECT=1` seulement si le proxy transmet `X-Forwarded-Proto`, `ALLOWED_HOSTS` si plusieurs noms.
- Base : SQLite convient pour un petit volume ; au-delà, PostgreSQL (modifier `DATABASES` dans `config/settings.py`). Sauvegardez la base.
- Limite de tentatives : elle utilise le cache local, donc par processus. Avec plusieurs processus, configurez un cache partagé (Redis ou base).
- Purge du journal (à planifier) : `python manage.py purger_journal --jours 180`.
- Notez la date d'expiration du secret client.

## Sécurité en place
Secret et jetons côté serveur ; sessions en base, cookies HttpOnly / SameSite=Lax / Secure en HTTPS, régénérées à la connexion ; CSRF Django sur tous les formulaires ;
déconnexion en POST ; CSP stricte hors administration ; HSTS ; échappement automatique des gabarits ; adresses `https://` seulement ; reCAPTCHA vérifié côté serveur si configuré ; 10 tentatives par 10 minutes et par adresse ; administration sous une adresse non standard.

## Limites connues
- L'administration utilise un compte Django avec mot de passe, séparé d'Entra ID. Utilisez un mot de passe long, restreignez l'accès (VPN ou liste d'adresses IP) et limitez le nombre de superutilisateurs. Une connexion à l'administration par Entra ID peut s'ajouter plus tard.
- Le journal contient des adresses e-mail et IP : informez vos utilisateurs et purgez-le régulièrement.
- Derrière un proxy, l'adresse vue par la limite de tentatives est celle du proxy, sauf configuration supplémentaire.
