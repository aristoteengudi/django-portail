from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from portal.models import JournalConnexion


class Command(BaseCommand):
    help = "Supprime les entrées du journal de connexion plus anciennes que N jours (défaut 180)."

    def add_arguments(self, parser):
        parser.add_argument("--jours", type=int, default=180)

    def handle(self, *args, **o):
        n, _ = JournalConnexion.objects.filter(date__lt=timezone.now() - timedelta(days=o["jours"])).delete()
        self.stdout.write(f"{n} entrée(s) supprimée(s).")
