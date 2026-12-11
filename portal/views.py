import hmac
import logging,traceback
from functools import wraps
from urllib.parse import quote

import requests
from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from . import msal_client
from .models import EspaceClient, JournalConnexion

log = logging.getLogger("portal")

def ip_of(request):
    return request.META.get("REMOTE_ADDR") or None


def journaliser(request, email, resultat, detail=""):
    JournalConnexion.objects.create(email=email[:254], ip=ip_of(request), resultat=resultat, detail=detail[:255])


def limite(request, mx=10, fen=600):
    k = "rl:" + (ip_of(request) or "?")
    cache.add(k, 0, fen)
    return cache.incr(k) > mx


def email_valide(e):
    try:
        validate_email(e)
        return len(e) <= 254
    except ValidationError:
        return False


def captcha_ok(request):
    if not settings.RECAPTCHA_SECRET:
        return True
    r = request.POST.get("g-recaptcha-response", "")
    if not r:
        return False
    try:
        j = requests.post("https://www.google.com/recaptcha/api/siteverify", timeout=10,
                          data={"secret": settings.RECAPTCHA_SECRET, "response": r, "remoteip": ip_of(request)}).json()
        return j.get("success") is True
    except Exception:
        return False


GRAPH = "https://graph.microsoft.com/v1.0"


def graph_get(url, token):
    """Effectue une requête GET authentifiée vers Microsoft Graph."""

    response = requests.get(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json"
        },
        timeout=20
    )

    if not response.ok:
        log.error(
            "Graph GET %s : HTTP %s - %s",
            url,
            response.status_code,
            response.text[:1000]
        )

        response.raise_for_status()

    return response.json()


def groupes_utilisateur(token):
    """
    Récupère les groupes directs et indirects
    de l'utilisateur connecté.
    """

    url = (
        f"{GRAPH}/me/transitiveMemberOf"
        "?$select=id,displayName,groupTypes,securityEnabled,mailEnabled"
        "&$top=100"
    )

    groupes = []

    while url:
        data = graph_get(url, token)

        for obj in data.get("value", []):
            if obj.get("@odata.type") == "#microsoft.graph.group":
                groupes.append(obj)

        url = data.get("@odata.nextLink")

    log.info("Graph : %d groupe(s) récupéré(s)", len(groupes))

    return groupes


def site_du_groupe(token, groupe):
    """
    Récupère le site SharePoint associé
    à un groupe Microsoft 365.
    """

    group_id = groupe.get("id")

    if not group_id:
        return None

    url = f"{GRAPH}/groups/{quote(group_id, safe='')}/sites/root"

    try:
        data = graph_get(url, token)

    except requests.HTTPError as ex:
        status = ex.response.status_code if ex.response is not None else 0

        # Certains groupes n'ont pas de site associé.
        if status == 404:
            return None

        raise

    site_url = str(data.get("webUrl") or "")

    if not site_url.startswith("https://"):
        return None

    if settings.PREFIXE_URL and settings.PREFIXE_URL not in site_url:
        return None

    return {
        "nom": data.get("displayName") or groupe.get("displayName") or site_url,
        "description": data.get("description") or "",
        "url": site_url
    }


def sites_graph(token):
    """
    Découverte des sites SharePoint à partir
    des groupes Microsoft 365 de l'utilisateur.
    """

    if not token:
        return []

    try:
        groupes = groupes_utilisateur(token)

        for g in groupes:
            print({
                "nom": g.get("displayName"),
                "id": g.get("id"),
                "groupTypes": g.get("groupTypes"),
                "securityEnabled": g.get("securityEnabled"),
                "mailEnabled": g.get("mailEnabled")
            })

        # Les groupes Microsoft 365 ont le type Unified.
        groupes_m365 = [
            g for g in groupes
            if "Unified" in (g.get("groupTypes") or [])
        ]

        log.info(
            "Graph : %d groupe(s) Microsoft 365 identifié(s)",
            len(groupes_m365)
        )

        sites = {}

        for groupe in groupes_m365:

            site = site_du_groupe(token, groupe)

            if site:
                sites[site["url"].rstrip("/").lower()] = site

        resultat = list(sites.values())

        log.info(
            "Graph : %d site(s) découvert(s) via les groupes Microsoft 365",
            len(resultat)
        )

        return resultat

    except requests.RequestException:
        log.exception("Erreur lors de la découverte des sites par groupes")
        raise


# def sites_graph(token):
#     if not token:
#         return []
#     body = {"requests": [{"entityTypes": ["site"], "query": {"queryString": "contentclass:STS_Site"}, "from": 0, "size": 50}]}
#     try:
#         r = requests.post("https://graph.microsoft.com/v1.0/search/query", json=body, timeout=15, headers={"Authorization": "Bearer " + token})
#         r.raise_for_status()
#         hits = r.json()["value"][0]["hitsContainers"][0].get("hits", [])
#         print(hits)
#     except Exception as ex:
#         log.error("graph: %s", ex)
#         print(ex)
#         return []
#
#     out = []
#     for h in hits:
#         res = h.get("resource", {})
#         u = str(res.get("webUrl", ""))
#         if u.startswith("https://") and (not settings.PREFIXE_URL or settings.PREFIXE_URL in u):
#             out.append({"nom": res.get("displayName") or res.get("name") or u, "description": res.get("description") or "", "url": u})
#     log.info("graph: %d site(s) renvoyés par Microsoft, %d conservés (PREFIXE_URL=%r)", len(hits), len(out), settings.PREFIXE_URL)
#
#     return out
#
#     # out = []
#     # for h in hits:
#     #     res = h.get("resource", {})
#     #     u = str(res.get("webUrl", ""))
#     #     if u.startswith("https://") and (not settings.PREFIXE_URL or settings.PREFIXE_URL in u):
#     #         out.append({"nom": res.get("displayName") or res.get("name") or u, "description": res.get("description") or "", "url": u})
#     # return out


def login_requis(f):
    @wraps(f)
    def w(request, *a, **k):
        if not request.session.get("user"):
            return redirect("index")
        return f(request, *a, **k)
    return w


def csrf_failure(request, reason=""):
    request.session["flash"] = "errAuth"
    return redirect("index")


def index(request):
    if request.session.get("user"):
        return redirect("home")
    err, email = request.session.pop("flash", ""), ""
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        if limite(request):
            err = "errRate"
        elif not email_valide(email):
            err = "errFormat"
        elif not captcha_ok(request):
            err = "errCaptcha"
        else:
            flow = msal_client.app().initiate_auth_code_flow(msal_client.scopes(), redirect_uri=settings.REDIRECT_URI, login_hint=email)
            if "auth_uri" not in flow:
                log.error("flux: %s", flow)
                err = "errAuth"
            else:
                request.session["flow"], request.session["flow_email"] = flow, email
                print(request.session.get("flow"))
                print(request.session.get("email"))
                journaliser(request, email, "tentative")
                return redirect(flow["auth_uri"])

    print(request.POST.get("email", "").strip())

    return render(request, "portal/login.html", {"err": err, "email": email})


def echec(request, email, pourquoi):
    log.warning("connexion refusée: %s", pourquoi)
    journaliser(request, email, "echec", pourquoi)
    request.session["flash"] = "errAuth"
    return redirect("index")


@require_GET
def callback(request):
    #request.session.flush()
    flow, email = request.session.pop("flow", None), request.session.pop("flow_email", "")
    if not flow or not hmac.compare_digest(str(flow.get("state", "")), request.GET.get("state", "")):
        return echec(request, email, "state invalide ou expiré")

    if "error" in request.GET:
        return echec(request, email, f"idp {request.GET.get('error')} {request.GET.get('error_description', '')[:150]}")
    try:
        res = msal_client.app().acquire_token_by_auth_code_flow(flow, request.GET.dict())
    except ValueError as ex:
        log.error(traceback.format_exc())
        #raise
        return echec(request, email, f"réponse invalide: {ex}")

    if "error" in res:
        return echec(request, email, f"jeton {res.get('error')} {str(res.get('error_description', ''))[:150]}")

    c = res.get("id_token_claims") or {}
    roles = c.get("roles") if isinstance(c.get("roles"), list) else []
    print(roles)
    email = c.get("preferred_username") or c.get("email") or email

    if settings.MODE == "graph":
        sites = sites_graph(res.get("access_token", ""))
    else:
        sites = []

    request.session.cycle_key()
    request.session["user"] = {"nom": c.get("name", ""), "email": email, "roles": roles}
    request.session["sites"] = sites
    print(sites)
    journaliser(request, email, "succes", f"{len(roles)} rôle(s)")
    return redirect("home")

# def callback(request):
#     #request.session.flush()
#     flow, email = request.session.pop("flow", None), request.session.pop("flow_email", "")
#     if not flow or not hmac.compare_digest(str(flow.get("state", "")), request.GET.get("state", "")):
#         return echec(request, email, "state invalide ou expiré")
#
#     if "error" in request.GET:
#         return echec(request, email, f"idp {request.GET.get('error')} {request.GET.get('error_description', '')[:150]}")
#     try:
#         res = msal_client.app().acquire_token_by_auth_code_flow(flow, request.GET.dict())
#     except ValueError as ex:
#         log.error(traceback.format_exc())
#         #raise
#         return echec(request, email, f"réponse invalide: {ex}")
#
#     if "error" in res:
#         return echec(request, email, f"jeton {res.get('error')} {str(res.get('error_description', ''))[:150]}")
#
#     c = res.get("id_token_claims") or {}
#     roles = c.get("roles") if isinstance(c.get("roles"), list) else []
#     print(roles)
#     email = c.get("preferred_username") or c.get("email") or email
#     sites = sites_graph(res.get("access_token", "")) if settings.MODE == "graph" else []
#     request.session.cycle_key()
#     request.session["user"] = {"nom": c.get("name", ""), "email": email, "roles": roles}
#     request.session["sites"] = sites
#     print(sites)
#     journaliser(request, email, "succes", f"{len(roles)} rôle(s)")
#     return redirect("home")


@login_requis
def home(request):
    u = request.session["user"]
    if settings.MODE == "graph":
        sites = request.session.get("sites", [])
        print(sites)
    else:  # lu en base à chaque visite : un changement dans l'administration est immédiat
        sites = [s for s in EspaceClient.objects.filter(actif=True, role__in=u["roles"]).values("nom", "description", "url").distinct()
                 if s["url"].startswith("https://")]


    if settings.REDIRECTION_AUTO and len(sites) == 1 and "stay" not in request.GET:
        return redirect(sites[0]["url"])
    #if len(sites) == 1 and "stay" not in request.GET:
        #return redirect(sites[0]["url"])
    return render(request, "portal/home.html", {"sites": sites, "prenom": (u["nom"].split(" ") or [""])[0]})


@require_POST
def deconnexion(request):
    request.session.flush()
    return redirect(f"https://login.microsoftonline.com/{quote(settings.TENANT_ID)}/oauth2/v2.0/logout"
                    f"?post_logout_redirect_uri={quote(settings.BASE_URL + '/', safe='')}")


def aide(request):
    return render(request, "portal/aide.html")
