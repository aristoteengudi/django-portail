from django import template
from portal.i18n import LANG

register = template.Library()


@register.simple_tag(takes_context=True)
def t(context, key):
    return LANG.get(context.get("lang", "fr"), LANG["fr"]).get(key, key)
