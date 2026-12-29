# Validation du TP ColdChain

Exécution locale du 29 décembre 2026 sous Windows, Python 3.15.0, Django 5.2.20 et DRF 3.18.3. Le fichier SQLite local de départ faisait 0 octet. Une copie a été faite avant migration. Avant extension, le client Django a reçu 200 sur /, 404 sur /latest/ sans mesure et 200 sur /api.

## Partie C · séquence vérifiée

Le test DHT.test_incidents.DetectionTests.test_sequence démarre avec zéro incident. Il envoie neuf POST JSON à /api/post avec APIClient, hum=50 et une horloge Django contrôlée. Les temps sont relatifs à la première réception.

| Minute | °C | Attendu | Observé en base |
|---:|---:|---|---|
| 0 | 5 | Aucun incident | 0 |
| 20 | 9 | Ouverture | 1 actif, min 9 et max 9 |
| 40 | 11 | Hausse du maximum | 1 actif, 9 à 11 |
| 60 | 1 | Baisse du minimum | 1 actif, 1 à 11 |
| 80 | 6 | Clôture | 0 actif, 1 clôturé, 1 à 11, durée 60 min |
| 100 | 2 | Borne normale | Toujours 1 clôturé |
| 120 | 8 | Borne normale | Toujours 1 clôturé |
| 140 | 9 | Nouvelle ouverture | 2 au total, 1 actif, 9 à 9 |
| 160 | null | État inchangé | 9 mesures, second incident actif depuis la minute 140, sans fin ni durée |

## Résultats par exigence

| Partie | Attendu | Résultat |
|---|---|---|
| A1 | Démarrage, migration, contrôle | Migrations initiales puis DHT.0003 appliquées, check sans erreur |
| A2 | Valeurs initiales, durée, clôture unique | Tests de séquence et ACK réussis, seconde clôture sans effet |
| A3 | Trois comptes ordinaires et rôles uniques | Trois connexions réussies, doublon TECH refusé par SQLite, profils visibles dans l’administration |
| A4 | Sessions et CSRF | Échec puis succès de connexion, redirections anonymes, logout GET 405, POST valide, POST sans jeton 403 |
| A5 | Détection atomique | Séquence conforme, retour 9 → 6 conservant min 9, erreur simulée annulant la mesure, ingestion MQTT vérifiée |
| A6 | Historique réservé, ordre et état vide | Sans profil 403, page vide puis tri décroissant validés |
| A7 | ACK par rôle, sans effet sur la fin | GET 405, sans profil 403, trois messages conservés avant et après clôture |
| B1 | Badges et Oui/Non | Deux états visibles dans Chrome |
| B2 | Personnalisation et refus de répétition | Rôle fourni par le client ignoré, formulaire masqué, second POST 403, texte original intact |
| B3 | Lectures privées et capteur compatible | Lectures anonymes refusées, authentifiées 200, POST local accepté, clé configurée vérifiée |
| B4 | Compteurs ouverts/clôturés | 1/0 puis 0/1 puis 1/1 |
| Bonus | Proposition sans migration | Schéma Acquittement expliqué dans le README |
| C | Régressions et preuves | 17 tests réussis dont les 5 tests préexistants, 5 captures |

Depuis backend, avec l’environnement du README, exécuter `& $python manage.py test`. Les tests utilisent une base SQLite isolée. Les appels Telegram sont simulés, y compris l’échec TimeoutError prévu par le test de nouvelle tentative. Aucun capteur physique ni destinataire réel utilisé.

## Preuves dans Chrome

Session indépendante sur SQLite en mémoire. Les neuf températures ont été envoyées à l’API à intervalles simulés de 20 minutes, avec une humidité fictive de 50 à 58 %. La table des mesures affiche la plus récente en premier. Les trois opérateurs se sont connectés successivement pour acquitter le premier incident clôturé. À 375 px, la largeur du document est restée de 375 px.

- [Tableau de bord](dashboard.png)
- [Profils sans jetons](profils.png)
- [Historique avant acquittement](incidents.png)
- [Séquence des mesures](sequence.png)
- [Trois acquittements et messages](ack.png)

Le code ESP32 fixe SAMPLE_MS à 1 200 000 ms. Compilation et essai physique à effectuer sur la carte, Arduino CLI indisponible ici.

Chrome a aussi confirmé le passage au mode sombre et la redirection vers la connexion au premier rafraîchissement après suppression des cookies de session (403 sur /api/readings).
