# ColdChain

Projet réalisé par **Mohamed Talhaoui** et **Mohamed Hrir**.

ColdChain surveille la température et l’humidité d’un réfrigérateur. Le tableau de bord affiche les mesures du DHT11 et les incidents détectés hors de la plage de 2 à 8 °C.

## Démarrer avec Docker Compose

Ouvrez Docker Desktop et lancez les commandes depuis le dossier qui contient `compose.yaml`.

Conservez votre fichier `.env` existant. Pour une première installation sans ce fichier, exécutez `sh setup.sh` dans Git Bash pour générer les clés Django et capteur. Gardez ce fichier privé.

```powershell
docker compose build migrate
docker compose up -d
docker compose ps -a
```

Le service `migrate` construit l’image partagée et applique les migrations au démarrage. L’état `Exited (0)` indique que les migrations ont réussi. Les services `web`, `mqtt`, `broker` et `alerts` restent actifs.

Ouvrez [ColdChain](http://127.0.0.1:8000/) et connectez-vous pour consulter le tableau de bord et [les incidents](http://127.0.0.1:8000/incidents/).

## Comptes opérateurs

Cette commande crée les comptes manquants. La saisie des mots de passe reste invisible. Chaque compte confirmé est enregistré immédiatement. En cas d’interruption, relancez la commande pour reprendre sans modifier les mots de passe existants.

```powershell
docker compose exec web python manage.py creer_operateurs
```

| Identifiant | Rôle |
|---|---|
| `tech` | Responsable technique |
| `manager` | Responsable du réfrigérateur |
| `ceo` | Direction générale |

Chaque opérateur peut acquitter un incident une fois, même après sa clôture. Pour changer un mot de passe, utilisez par exemple `docker compose exec web python manage.py changepassword tech`.

## Capteur

Le service `mqtt` reçoit les mesures sur le sujet `coldchain/readings` par défaut. Vérifiez le port publié avec `docker compose port broker 1883`. Consultez le [guide ESP32](firmware/README.md) pour le câblage et la configuration.

Les capteurs HTTP peuvent envoyer `{"temp":5.3,"hum":72}` à `POST /api/post` avec l’en-tête `X-Sensor-Key` correspondant à `SENSOR_KEY` dans `.env`.

## Maintenance

```powershell
# Consulter les journaux
docker compose logs --tail 50 web mqtt broker alerts

# Lancer les tests sur une base isolée
docker compose exec web python manage.py test

# Reconstruire et appliquer les changements du projet
docker compose build migrate
docker compose up -d

# Arrêter les services en conservant les données
docker compose stop
```

SQLite conserve les mesures, les comptes et les incidents dans `/data/db.sqlite3` sur le volume Docker `data`. La commande `docker compose down -v` supprime ce volume et ses données.
