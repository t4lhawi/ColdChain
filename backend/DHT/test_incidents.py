from datetime import timedelta
from secrets import token_urlsafe
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .models import Dht11, Incident, Operateur
from .services.mqtt import receive


@override_settings(SENSOR_KEY="")
class DetectionTests(TestCase):
    def setUp(self):
        self.api = APIClient()

    def envoyer(self, temp):
        response = self.api.post("/api/post", {"temp": temp, "hum": 50}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["temp"], temp)

    def test_sequence(self):
        depart = timezone.now()
        # L’horloge de Django fournit le dt auto_now_add du vrai point d’entrée.
        for n, (temp, total, actif, minimum, maximum) in enumerate([
            (5, 0, False, None, None),
            (9, 1, True, 9, 9),
            (11, 1, True, 9, 11),
            (1, 1, True, 1, 11),
            (6, 1, False, 1, 11),
            (2, 1, False, 1, 11),
            (8, 1, False, 1, 11),
            (9, 2, True, 9, 9),
            (None, 2, True, 9, 9),
        ]):
            with self.subTest(temp=temp, n=n):
                instant = depart + timedelta(minutes=n * 20)
                with patch("django.utils.timezone.now", return_value=instant):
                    self.envoyer(temp)
                self.assertEqual(Incident.objects.count(), total)
                self.assertEqual(Incident.objects.filter(en_cours=True).count(), int(actif))
                if total:
                    i = Incident.objects.latest("pk")
                    self.assertEqual((i.en_cours, i.temperature_min, i.temperature_max),
                                     (actif, minimum, maximum))
                    if actif:
                        self.assertIsNone(i.fin)
                        self.assertIsNone(i.duree)
        self.assertEqual(Dht11.objects.count(), 9)
        self.assertEqual(i.debut, depart + timedelta(minutes=140))
        premier = Incident.objects.earliest("pk")
        self.assertEqual(premier.debut, depart + timedelta(minutes=20))
        premier.cloturer(depart + timedelta(hours=3))
        premier.refresh_from_db()
        self.assertEqual(premier.fin, depart + timedelta(minutes=80))
        self.assertEqual(premier.duree, timedelta(minutes=60))

    def test_extremes_et_null(self):
        for t in [None, 9, 6]:
            self.envoyer(t)
        i = Incident.objects.get()
        self.assertEqual((i.temperature_min, i.temperature_max), (9, 9))

    def test_atomicite(self):
        with patch("DHT.api.traiter_mesure", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.envoyer(9)
        self.assertFalse(Dht11.objects.exists())

    def test_capteur(self):
        data = {"temp": 5, "hum": 50}
        self.assertEqual(self.api.post("/api/post", data, REMOTE_ADDR="192.0.2.1").status_code, 403)
        for invalid in [{"hum": 50}, {"temp": "NaN", "hum": 50}, {"temp": 2, "hum": None}]:
            self.assertEqual(self.api.post("/api/post", invalid, format="json").status_code, 400)
        self.assertEqual(self.api.post("/api/post", data).status_code, 201)

    def test_mqtt(self):
        receive(None, None, SimpleNamespace(retain=False, payload=b'{"temp":10,"hum":50}'))
        self.assertEqual(Incident.objects.get().temperature_max, 10)


@override_settings(SENSOR_KEY="")
class OperateurTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = token_urlsafe(24)
        with patch("DHT.management.commands.creer_operateurs.getpass", return_value=cls.password):
            call_command("creer_operateurs")
        cls.users = list(get_user_model().objects.order_by("pk"))
        cls.visiteur = get_user_model().objects.create_user("visiteur")

    def test_comptes(self):
        self.assertEqual([u.username for u in self.users], ["tech", "manager", "ceo"])
        for user in self.users:
            self.assertFalse(user.is_staff or user.is_superuser)
            self.assertTrue(self.client.login(username=user.username, password=self.password))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Operateur.objects.create(user=self.visiteur, role="TECH", telephone="0")

    def test_anonyme(self):
        for path in ["/", "/latest/", "/graph_temp/", "/graph_hum/", "/incidents/", "/incidents/1/ack/"]:
            self.assertRedirects(self.client.get(path), "/login/?next=" + path)
        for path in ["/api", "/api/readings"]:
            self.assertIn(self.client.get(path).status_code, (401, 403))

    def test_session(self):
        login = {"username": "tech", "password": "incorrect"}
        self.assertContains(self.client.post("/login/", login), "incorrect")
        login["password"] = self.password
        self.assertRedirects(self.client.post("/login/", login), "/")
        for path in ["/", "/graph_temp/", "/graph_hum/"]:
            self.assertContains(self.client.get(path), "Responsable technique")
        self.assertEqual(self.client.get("/latest/").status_code, 404)
        Dht11.objects.create(temp=7, hum=50)
        self.assertEqual(self.client.get("/latest/").json()["temperature"], 7)
        self.assertEqual(self.client.get("/api").json()["data"][0]["temp"], 7)
        self.assertEqual(self.client.get("/api/readings").json()["rows"][0]["hum"], 50)
        self.assertEqual(self.client.get("/logout/").status_code, 405)
        self.assertRedirects(self.client.post("/logout/"), "/login/")
        self.assertRedirects(self.client.get("/"), "/login/?next=/")

    def test_sans_profil(self):
        self.client.force_login(self.visiteur)
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/incidents/").status_code, 403)
        self.assertEqual(self.client.post("/incidents/1/ack/").status_code, 403)

    def test_compteurs(self):
        self.client.force_login(self.users[0])
        self.assertContains(self.client.get("/incidents/"), "Aucun incident")
        for temp, ouverts, fermes in [(9, 1, 0), (6, 0, 1), (1, 1, 1)]:
            self.client.post("/api/post", {"temp": temp, "hum": 50})
            page = self.client.get("/incidents/")
            self.assertContains(page, f"En cours · {ouverts}")
            self.assertContains(page, f"Clôturés · {fermes}")
        self.assertTrue(page.context["incidents"][0].en_cours)

    def test_ack(self):
        self.client.post("/api/post", {"temp": 9, "hum": 50})
        i = Incident.objects.get()
        self.assertEqual((i.en_cours, i.ack1, i.fin), (True, False, None))
        url = f"/incidents/{i.pk}/ack/"
        fin = None
        for n, user in enumerate(self.users, 1):
            self.client.force_login(user)
            self.assertEqual(self.client.get(url).status_code, 405)
            self.assertContains(self.client.get("/incidents/"), "Acquitter")
            data = {"role": "CEO", "message": user.username, "message1": "faux"}
            self.assertRedirects(self.client.post(url, data), "/incidents/")
            self.assertNotContains(self.client.get("/incidents/"), "Acquitter")
            self.assertEqual(self.client.post(url, {"message": "bis"}).status_code, 403)
            i.refresh_from_db()
            self.assertEqual(i.fin, fin)
            self.assertEqual(i.en_cours, fin is None)
            for k, autre in enumerate(self.users, 1):
                self.assertEqual(getattr(i, f"ack{k}"), k <= n)
                self.assertEqual(getattr(i, f"message{k}"), autre.username if k <= n else "")
            if n == 1:
                self.client.post("/api/post", {"temp": 6, "hum": 50})
                i.refresh_from_db()
                fin = i.fin
                self.assertIsNotNone(fin)

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/login/").status_code, 403)
        client.force_login(self.users[0])
        self.assertEqual(client.post("/logout/").status_code, 403)
        self.assertEqual(client.post("/incidents/1/ack/").status_code, 403)


class CreationTests(TestCase):
    def test_reprise_apres_interruption(self):
        premier, suivant = token_urlsafe(24), token_urlsafe(24)
        saisie = "DHT.management.commands.creer_operateurs.getpass"
        with patch(saisie, side_effect=["123", premier, "erreur", premier, premier, EOFError]):
            with self.assertRaises(EOFError):
                call_command("creer_operateurs")
        self.assertTrue(self.client.login(username="tech", password=premier))
        with patch(saisie, side_effect=[suivant] * 4):
            call_command("creer_operateurs")
        self.assertEqual(Operateur.objects.count(), 3)
        self.assertTrue(self.client.login(username="tech", password=premier))
        self.assertTrue(self.client.login(username="manager", password=suivant))
