from django.conf import settings


def base(request):
    lang = getattr(request, "lang", "fr")
    return {"lang": lang, "other": "en" if lang == "fr" else "fr", "org": settings.ORGANISATION, "nom": settings.NOM_PORTAIL,
            "rc_key": settings.RECAPTCHA_SITE_KEY, "contact": settings.CONTACT_EMAIL}
