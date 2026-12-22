# Sources de STO Live Translator v0.69 LCARS

Pour jouer, [téléchargez la version Windows complète](https://github.com/Kjanalegt/Star-Trek-Online-Translator/releases/download/v0.69-LCARS/STO-Live-v0.69-LCARS.zip). Ce dossier regroupe les sources du logiciel. Le lanceur compilé, Python et les bibliothèques Windows sont distribués avec la release.

## Repères dans le code

| Fichier | Rôle |
| --- | --- |
| [launcher.c](launcher.c) et [bootstrap.py](bootstrap.py) | Démarrage Windows sans console |
| [lcars.py](lcars.py) | Accueil, détection du chatlog, progression et historique |
| [live.py](live.py) | Fenêtres de traduction, raccourcis et file de traitement |
| [chatlog.py](chatlog.py) | Lecture des entrées Mission et NPC |
| [translation_engines.py](translation_engines.py) et [argos_worker.py](argos_worker.py) | Moteurs OpenAI et Argos |
| [sto_lexicon.py](sto_lexicon.py), [sto_french.py](sto_french.py), [temporal_fr.py](temporal_fr.py) et [vouvoiement.py](vouvoiement.py) | Lexique et corrections du français |
| [setup_local.py](setup_local.py) et [install_argos.py](install_argos.py) | Installation du moteur local et vérification des téléchargements |

## Tester une modification sous Windows

1. Extrayez la release dans un dossier de travail distinct, lancez `LANCER.exe` et terminez l’installation d’Argos.
2. Fermez le programme. Copiez les scripts Python modifiés dans `STO_Live\app`. Conservez le dossier `python` et son fichier `python313._pth`.
3. Dans un terminal ouvert dans `STO_Live\app`, lancez `.\python\python.exe test_live.py`.
4. Relancez `LANCER.exe` pour contrôler l’affichage en jeu. Pour recompiler le lanceur, utilisez la commande en tête de `launcher.c` et placez le binaire à côté du dossier `app`.

Gardez le dossier de travail hors du dépôt. Les journaux, les exports de session et le cache peuvent contenir des données personnelles.
