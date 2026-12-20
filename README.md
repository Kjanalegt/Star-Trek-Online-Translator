# 🖖 STO Live Translator

Traduisez en direct les dialogues de **Star Trek Online** de l’anglais vers le français. Affichez les traductions dans une fenêtre de chat ou en sous-titres par-dessus le jeu.

**Windows 64 bits · Python inclus · Traduction locale gratuite sans clé API**

**[⬇ Télécharger STO Live Translator v0.67 pour Windows 64 bits (11 Mo)](https://github.com/Kjanalegt/Star-Trek-Online-Translator/raw/refs/heads/main/v0.67-Public.zip)**

(Demo ancienne version sous GTP Mini4o : https://www.youtube.com/watch?v=eekPSeSTQIE&lc=UgzOwiTks4XXKc8Hlhx4AaABAg.AedgqJY0KEDAedqin02p8V )

## Démarrage rapide

1. Téléchargez `v0.67-Public.zip` et extrayez toute l’archive.
2. Double-cliquez sur `LANCER.bat`. Au premier démarrage, laissez la console ouverte pendant le téléchargement automatique des dépendances et du modèle (environ 160 Mo).
3. Dans le chat de STO, tapez `/chatlog 1`, puis parlez à un PNJ.
4. Dans l’onglet **Direct** du traducteur, sélectionnez le dossier `Live\logs\GameClient` de votre installation de STO.
5. Activez la **chatbox** ou les **sous-titres**, puis cliquez sur **Démarrer en direct**.

Pour vérifier la configuration sans attendre une nouvelle réplique, cliquez sur **Tester les 5 derniers dialogues**.

## Choisir un moteur

| Moteur | Fonctionnement |
|---|---|
| **Argos • STO** | Gratuit et local par défaut. Après installation, la traduction fonctionne hors ligne. Le lexique est personnalisable. |
| **OpenAI • GPT-6 Luna** | Facultatif et payant. Les dialogues et les consignes sont envoyés à OpenAI. Le guide `CLE_OPENAI.html` explique comment utiliser votre clé API. |

<details>
<summary>Voir le lexique et le test de traduction</summary>

![Onglet Traduction avec le moteur local et le lexique STO](images/traduction.png)

</details>

## En jeu

Privilégiez le mode **fenêtré sans bordure**. Placez les fenêtres de traduction, puis verrouillez-les pour que vos clics passent à travers. Réduisez le panneau en badge pour continuer à jouer.

| Action | Effet |
|---|---|
| Clic gauche sur le badge | Afficher ou masquer les fenêtres |
| Double-clic gauche | Verrouiller ou déverrouiller les fenêtres |
| Clic droit ou **F2** | Rouvrir le panneau. F2 s’active dans **Direct**. |

## Un dialogue manque ?

Le traducteur lit les entrées `NPC` et `Mission` du journal du jeu. Les textes absents du journal ne peuvent pas être traduits. Si les sous-titres restent vides, activez la **chatbox** pour voir aussi les répliques des personnages nommés.

Pour arrêter l’enregistrement du journal, tapez `/chatlog 0` dans le jeu.

## Code source

Le dossier [src](src/) contient les scripts de la version publique, les lanceurs Windows et les tests. Le téléchargement en haut de page inclut aussi Python et permet de démarrer directement avec `LANCER.bat`.

<details>
<summary>Exécuter les sources sous Windows x64</summary>

1. Extrayez [Python 3.13.17 embarqué x64](https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip) dans `src/python/` en conservant le fichier `python313._pth` fourni dans ce dépôt.
2. Exécutez `src/LANCER.bat` pour installer les dépendances et le modèle.
3. Depuis le dossier `src`, lancez `python\python.exe test_live.py` pour exécuter les tests.

</details>

---

Projet communautaire indépendant, sans affiliation avec Star Trek Online.
