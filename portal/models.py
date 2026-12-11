from django.core.exceptions import ValidationError
from django.db import models


def https_seulement(v):
    if not v.startswith("https://"):
        raise ValidationError("L'adresse doit commencer par https://")


class EspaceClient(models.Model):
    nom = models.CharField(max_length=120)
    description = models.CharField(max_length=255, blank=True)
    url = models.URLField("adresse du site SharePoint", max_length=500, validators=[https_seulement])
    role = models.CharField("rôle Entra ID", max_length=100,
                            help_text="Valeur exacte du rôle d'application (ex. client-a). Tout utilisateur qui a ce rôle voit cet espace.")
    actif = models.BooleanField(default=True)
    ordre = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordre", "nom"]
        verbose_name, verbose_name_plural = "espace client", "espaces clients"

    def __str__(self):
        return f"{self.nom} ({self.role})"


class JournalConnexion(models.Model):
    RESULTATS = [("tentative", "Tentative"), ("succes", "Succès"), ("echec", "Échec")]
    date = models.DateTimeField(auto_now_add=True, db_index=True)
    email = models.CharField(max_length=254, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    resultat = models.CharField(max_length=20, choices=RESULTATS)
    detail = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-date"]
        verbose_name, verbose_name_plural = "entrée du journal", "journal des connexions"
