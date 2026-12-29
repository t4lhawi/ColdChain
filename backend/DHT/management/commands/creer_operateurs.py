from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from DHT.models import Operateur


class Command(BaseCommand):
    help = "Créer les trois comptes locaux sans modifier les comptes existants."

    def demander_mot_de_passe(self, user):
        while True:
            password = getpass(f"Mot de passe de {user.username} : ")
            try:
                validate_password(password, user)
            except ValidationError as exc:
                self.stderr.write(" ".join(exc.messages))
                continue
            if password == getpass("Confirmer : "):
                return password
            self.stderr.write("Les mots de passe diffèrent. Réessayez.")

    def handle(self, *args, **options):
        User = get_user_model()
        self.stdout.write("La saisie reste invisible. Utilisez au moins 8 caractères, avec des lettres et des chiffres.")
        for n, role in enumerate(Operateur.Role, 1):
            nom = role.value.lower()
            if Operateur.objects.filter(user__username=nom, role=role).exists():
                self.stdout.write(f"{nom} existe déjà. Mot de passe inchangé.")
                continue
            if User.objects.filter(username=nom).exists() or Operateur.objects.filter(role=role).exists():
                raise CommandError(f"Compte ou rôle déjà pris ({nom}). Vérifiez les profils.")
            user = User(username=nom, first_name=nom.capitalize(), last_name="Démo",
                        email=f"{nom}@example.org")
            user.set_password(self.demander_mot_de_passe(user))
            # Chaque profil est enregistré avec son compte avant la saisie suivante.
            with transaction.atomic():
                user.save()
                Operateur.objects.create(user=user, role=role, telephone=f"000000000{n}")
            self.stdout.write(f"Compte {nom} créé. Vous pouvez vous connecter.")
