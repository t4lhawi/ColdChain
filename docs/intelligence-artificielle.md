# Prévision de température et détection des anomalies

## Acquisition et intégration

Le DHT11 fournit une température en °C et une humidité relative en %. Django enregistre l’heure de réception en UTC. Le chemin HTTP passe par Dhtviews et le chemin MQTT par receive. Tous deux valident les données, écrivent Dht11 puis traitent les incidents dans une transaction. Après validation de cette transaction, DHT/services/forecast.py tente la prévision. Le traitement est synchrone et peut ajouter de la latence. Une erreur du modèle est journalisée sans annuler les écritures métier.

```text
HTTP /api/post ou MQTT → Dht11 → incidents sur observations réelles
                              ↓ après validation de la transaction
                 historique récent + modèle sensor.joblib
                              ↓
           Prediction + score facultatif → API privée → React et Chart.js
```

Une prédiction porte sur une mesure et une version uniques. Elle conserve la valeur initiale, la date de création, l’échéance calculée depuis dt, le modèle, sa MAE de test, le statut et le résultat éventuel du détecteur. La première température valide à proximité de l’échéance renseigne actual et actual_at. Une cible absente reste inconnue. Le graphique utilise les horodatages réels des observations et les échéances des prévisions. La carte courante exclut les prévisions expirées.

## Sources et préparation

Le dossier backend/machine_learning contient les étapes suivantes.

| Module | Rôle |
|---|---|
| synthetic.py | Simulation reproductible de 30 jours avec graine 42, cycles de refroidissement, ouvertures et coupures. Aucun accès à SQLite |
| preprocessing.py | Conversion UTC, tri, contrôle des dates et doublons, humidité, états binaires et cadence |
| feature_engineering.py | Décalages passés, fenêtres, cibles et séparation chronologique |
| train.py et evaluation.py | Comparaison, sélection, réentraînement, mesures d’erreur et enregistrement |
| predict.py | Lecture en cache du fichier de la bonne source, contrôle des entrées et règles de statut |
| anomaly_detection.py | Isolation Forest facultatif et perturbations contrôlées |

**Tutoriel.** Le CSV original était absent. Le notebook livré a été exécuté avec synthetic_cold_chain.csv, une simulation indépendante. Chaque ligne contient Timestamp, Temperature, Humidity, Ambient_Temp, Door_Status, Compressor et Power_Status. Les trois états valent 0 ou 1. Les six valeurs courantes et les températures à −5, −10 et −15 minutes donnent neuf entrées. La cible est à +15 minutes. Les 43 200 lignes complètes sont séparées par 43 199 intervalles d’une minute. L’exploration affiche les statistiques et les courbes de la première journée.

**Capteur.** Les cinq mesures initiales ont des intervalles de 29,1 à 1 388,3 secondes, avec une médiane de 45,7 secondes. Elles ne constituent pas une série exploitable. Au moins 80 % des 60 derniers intervalles disponibles doivent correspondre à une cadence acceptée. La tolérance vaut 5 secondes pour une minute et 60 secondes pour vingt minutes. Chaque fenêtre exige trois observations consécutives complètes. Les entrées sont les températures et humidités courantes et aux deux pas précédents, la moyenne et l’écart type de température sur ces trois points, la dernière variation thermique et la pente en °C/minute. Les fenêtres irrégulières sont exclues. Aucun état de porte, de moteur ou d’alimentation n’est inventé.

À dix secondes, les trois dernières mesures doivent respecter la cadence à deux secondes près. La cible est la température observée au plus près de l’échéance à une minute, avec une tolérance de deux secondes. Une perte de paquet entre la fenêtre et la cible est admise. Aucune cible n’est interpolée. À une minute, la cible est quinze pas plus tard. À vingt minutes, elle correspond au prochain relevé. Pour ces deux cadences, les intervalles intermédiaires et l’écart total sont vérifiés.

L’entraînement standard exige 100 exemples valides et une température variable. À dix secondes seulement, la commande `docker compose exec mqtt python manage.py train_model --source sensor --anomalies --pilot` permet un essai dès 32 exemples. Le tableau de bord indique si le modèle utilise moins de 100 exemples. Relancer la commande sans `--pilot` dès que l’historique le permet. Il faut collecter bien davantage de cycles, notamment des excursions, pour juger de la généralisation.

## Sélection et mesure de la performance

Les entrées ne contiennent ni cible ni statistique future. Après retrait des extrémités, 43 170 exemples restent dans la simulation. Les derniers 20 % sont réservés au test. On retire toute cible d’apprentissage qui atteint la première date de test. Les matrices obtenues sont (34 521, 9) et (8 634, 9). Le même principe s’applique à la validation interne des derniers 20 % de l’entraînement. La plus petite MAE interne désigne le modèle, persistance comprise, avant toute évaluation finale. La forêt utilise 30 arbres, profondeur maximale 12, graine 42 et n_jobs=-1.

Résultats du notebook exécuté sur la simulation de remplacement, arrondis. Les erreurs sont en °C. Une MAE mesure la moyenne des écarts absolus. La RMSE pénalise davantage les erreurs importantes. Un R² négatif indique une erreur quadratique supérieure à celle de la moyenne des cibles du test.

| Méthode | MAE | RMSE | R² | Précision | Rappel | Fausses alertes |
|---|---:|---:|---:|---:|---:|---:|
| Persistance | 1,2818 | 1,4864 | −1,1348 | non définie | 0 % | 0 |
| Régression linéaire | 0,6066 | 0,8293 | 0,3355 | 34,48 % | 61,22 % | 57 |
| Forêt aléatoire | 0,3706 | 0,6159 | 0,6335 | 100 % | 38,78 % | 0 |

Une alerte est évaluée seulement si la mesure actuelle est normale. Le risque de référence est une sortie de [2, 8] à l’heure cible. La précision divise les alertes justes par les alertes émises. Le rappel divise les alertes justes par les sorties réelles. Un dénominateur nul donne une valeur absente. Il s’agit de points temporels, pas de décomptes d’incidents distincts. La forêt manque la majorité des sorties futures malgré sa faible MAE. Ces résultats dépendent du simulateur et des versions des bibliothèques. Ils ne mesurent pas le réfrigérateur réel.

## Anomalies et limites

L’option --anomalies ajuste Isolation Forest uniquement sur l’entraînement avec une contamination supposée de 2 %. Ses entrées sont la température, l’humidité, leurs différences et la moyenne et l’écart type thermiques sur trois points. Le score affiché est l’opposé de decision_function. Un score positif signale une observation atypique. Ce score ne représente pas une probabilité.

| Perturbation de la dernière valeur de la première fenêtre de test | Score du notebook | Résultat |
|---|---:|---|
| Aucune | −0,2164 | Normal |
| +10 °C | 0,1024 | Détectée |
| −10 °C | 0,0031 | Détectée |
| +30 points d’humidité | −0,0352 | Non détectée |
| +6 °C et −25 points d’humidité | 0,1365 | Détectée |

Ces cinq essais ponctuels ne suffisent pas à estimer un taux de panne. Une variation d’humidité peut passer inaperçue. La validation terrain doit couvrir les changements de régime, les défauts de mesure et des périodes annotées. Aucune prévision ponctuelle ne garantit la détection d’une excursion intermédiaire.

## Exploitation et vérification

Les commandes Docker du [README](../README.md) entraînent explicitement les modèles et évaluent les résultats enregistrés. evaluate_model ajoute les erreurs observées après déploiement pour la version sensor courante quand ses cibles sont connues. Joblib conserve l’estimateur, la source, la version, les dates, la liste ordonnée des entrées, l’intervalle, l’horizon et les scores dans /data/models. Seuls les artefacts produits par le projet doivent être chargés. Chaque conteneur détecte le remplacement du fichier. Le modèle tutorial ne sert jamais au tableau réel.

| GET authentifié | Réponse |
|---|---|
| /api/ai/prediction/ | Dernière mesure, prévision exploitable ou indisponibilité, statut et anomalie |
| /api/ai/history/ | Jusqu’à 500 prédictions récentes, avec échéances et valeurs de contrôle |
| /api/ai/anomalies/ | Jusqu’à 500 anomalies détectées, avec scores et dates |
| /api/ai/metrics/ | Disponibilité et métadonnées du seul modèle capteur |

Lancer les tests avec `docker compose exec web python manage.py test`. Les tests utilisent une base isolée et des modèles temporaires. Vérifier les six couples de températures demandés, les deux fréquences, les trous de mesure, les erreurs après validation, les droits et l’indépendance des incidents. La priorité est donnée à tout incident en cours, puis au risque prévu lorsque la température actuelle est normale. Les bornes sont inclusives. Seule une mesure réelle peut clôturer un incident.

Pour reproduire le [notebook](../backend/machine_learning/notebooks/TP_Cold_Chain.ipynb), copier le CSV généré avec `docker compose cp web:/app/machine_learning/data/synthetic_cold_chain.csv .`, puis ouvrir le notebook dans Colab et téléverser le CSV à la demande. Dans Jupyter, placer le fichier à côté du notebook ou dans ../data. Le notebook fonctionne indépendamment du serveur.

## Vérification de l’interface

[Capture du tableau de bord sur données de simulation](ia-simulation.png). Ce contrôle distinct utilise une base en mémoire, une série sinusoïdale artificielle à 20 minutes et un modèle temporaire. La MAE arrondie à zéro sur cette série déterministe est propre à cet essai graphique. Elle ne décrit ni le CSV du tutoriel ni le capteur. Chrome a affiché les mesures et les prévisions aux heures cibles et conservé une largeur de page de 375 px sur un écran de 375 px.

Le 29 décembre 2026, les 25 tests Django ont réussi dans Docker, dont les 18 tests existants. Les simulations de panne et de livraison de messages ne contactent aucun destinataire réel.
