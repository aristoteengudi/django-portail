from unittest import mock

from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from .models import EspaceClient, JournalConnexion
from .views import sites_graph


class Faux:
    """Remplace MSAL : aucun appel réseau."""
    resultat = {}

    def initiate_auth_code_flow(self, scopes, redirect_uri, login_hint):
        self.dernier = (scopes, redirect_uri, login_hint)
        return {"state": "st-1", "auth_uri": "https://login.microsoftonline.com/t/authorize?login_hint=" + login_hint}

    def acquire_token_by_auth_code_flow(self, flow, args):
        return self.resultat


class PortailTests(TestCase):
    def setUp(self):
        self.faux = Faux()
        p = mock.patch("portal.views.msal_client.app", return_value=self.faux)
        p.start(); self.addCleanup(p.stop)
        self.faux.resultat = {"id_token_claims": {"name": "Aristote Test", "preferred_username": "a@b.com", "roles": ["client-a"]}, "access_token": "tk"}
        EspaceClient.objects.create(nom="Projet A", url="https://x.sharepoint.com/sites/A", role="client-a")
        cache = __import__("django.core.cache", fromlist=["cache"]).cache; cache.clear()

    def connecter(self, c=None):
        c = c or Client()
        c.post("/", {"email": "a@b.com"})
        return c, c.get("/callback?state=st-1&code=1")

    def test_connexion_et_redirection_un_site(self):
        c, r = self.connecter()
        self.assertEqual(r.url, "/accueil")
        self.assertEqual(c.get("/accueil").url, "https://x.sharepoint.com/sites/A")
        self.assertEqual(self.faux.dernier, (["User.Read"], "http://localhost:8000/callback", "a@b.com"))

    def test_email_invalide(self):
        self.assertContains(Client().post("/", {"email": "abc"}), "adresse e-mail valide")

    def test_csrf_impose(self):
        r = Client(enforce_csrf_checks=True).post("/", {"email": "a@b.com"})
        self.assertEqual(r.status_code, 302); self.assertEqual(r.url, "/")

    def test_state_inconnu_et_rejeu(self):
        c = Client()
        self.assertEqual(c.get("/callback?state=zzz&code=1").url, "/")
        c, _ = self.connecter()
        c2 = Client(); c2.cookies = c.cookies
        self.assertEqual(c2.get("/callback?state=st-1&code=1").url, "/")  # le flux a été consommé

    def test_erreur_idp_et_journal(self):
        c = Client(); c.post("/", {"email": "a@b.com"})
        self.assertEqual(c.get("/callback?state=st-1&error=access_denied").url, "/")
        self.assertEqual(list(JournalConnexion.objects.values_list("resultat", flat=True).order_by("id")), ["tentative", "echec"])

    def test_erreur_msal(self):
        self.faux.resultat = {"error": "invalid_grant", "error_description": "x"}
        c, r = self.connecter()
        self.assertEqual(r.url, "/"); self.assertFalse(c.session.get("user"))

    def test_deux_espaces_inactif_et_xss(self):
        EspaceClient.objects.create(nom="<script>x</script>", url="https://x.sharepoint.com/sites/B", role="client-a")
        EspaceClient.objects.create(nom="Caché", url="https://x.sharepoint.com/sites/C", role="client-a", actif=False)
        EspaceClient.objects.create(nom="Autre client", url="https://x.sharepoint.com/sites/D", role="client-b")
        c, _ = self.connecter(); h = c.get("/accueil").content.decode()
        self.assertIn("Projet A", h); self.assertIn("&lt;script&gt;", h)
        self.assertNotIn("<script>x", h); self.assertNotIn("Caché", h); self.assertNotIn("Autre client", h)

    def test_aucun_role(self):
        self.faux.resultat["id_token_claims"]["roles"] = []
        c, _ = self.connecter()
        self.assertContains(c.get("/accueil"), "Aucun espace")

    def test_changement_admin_immediat(self):
        c, _ = self.connecter()
        EspaceClient.objects.update(actif=False)
        self.assertContains(c.get("/accueil"), "Aucun espace")

    def test_http_refuse_par_le_modele(self):
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            EspaceClient(nom="n", url="http://x.com", role="r").full_clean()

    @override_settings(MODE="graph", PREFIXE_URL="/sites/Projet")
    def test_mode_graph(self):
        class R:
            def raise_for_status(s): pass
            def json(s): return {"value": [{"hitsContainers": [{"hits": [
                {"resource": {"webUrl": "https://t.sharepoint.com/sites/ProjetA", "displayName": "Projet A"}},
                {"resource": {"webUrl": "https://t.sharepoint.com/sites/Autre", "displayName": "Autre"}},
                {"resource": {"webUrl": "javascript:x/sites/Projet", "displayName": "Mal"}}]}]}]}
        with mock.patch("portal.views.requests.post", return_value=R()):
            self.assertEqual([s["nom"] for s in sites_graph("tk")], ["Projet A"])
            c, _ = self.connecter()
        self.assertEqual(self.faux.dernier[0], ["https://graph.microsoft.com/Sites.Read.All"])
        self.assertEqual(c.get("/accueil").url, "https://t.sharepoint.com/sites/ProjetA")

    def test_deconnexion(self):
        EspaceClient.objects.create(nom="B", url="https://x.sharepoint.com/sites/B", role="client-a")
        c, _ = self.connecter()
        self.assertEqual(c.get("/logout").status_code, 405)
        r = c.post("/logout")
        self.assertIn("oauth2/v2.0/logout", r.url); self.assertEqual(c.get("/accueil").url, "/")

    def test_limite_de_tentatives(self):
        c = Client()
        for _ in range(10): c.post("/", {"email": "abc"})
        self.assertContains(c.post("/", {"email": "abc"}), "Trop de tentatives")

    def test_en_tetes_langue_admin(self):
        c = Client(); r = c.get("/")
        self.assertIn("frame-ancestors 'none'", r["Content-Security-Policy"]); self.assertEqual(r["X-Frame-Options"], "DENY")
        self.assertContains(c.get("/?lang=en"), "Continue"); self.assertContains(c.get("/"), "Continue")
        self.assertNotIn("Content-Security-Policy", c.get("/gestion/login/"))
        self.assertEqual(c.get("/gestion/").status_code, 302)
        self.assertEqual(c.get("/admin/").status_code, 404)

    def test_purge_journal(self):
        JournalConnexion.objects.create(email="a", resultat="succes")
        JournalConnexion.objects.update(date="2020-01-01T00:00:00Z")
        call_command("purger_journal", "--jours", "30", verbosity=0)
        self.assertEqual(JournalConnexion.objects.count(), 0)

    def test_session_en_base(self):
        c, _ = self.connecter()
        self.assertNotIn("Aristote", c.cookies["portail"].value)  # le cookie ne contient qu'un identifiant
