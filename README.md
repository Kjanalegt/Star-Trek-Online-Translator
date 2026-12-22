![STO Live Translator — anglais vers français](images/sto-lcars.png)

<p align="center">
  <strong>Suivez les dialogues de Star Trek Online en français, directement dans le jeu.</strong><br>
  Windows 64 bits · Python inclus · Traduction locale gratuite sans clé API
</p>

<h3 align="center"><a href="https://github.com/Kjanalegt/Star-Trek-Online-Translator/releases/download/v0.69-LCARS/STO-Live-v0.69-LCARS.zip">⬇ Télécharger la v0.69 LCARS pour Windows · 70 Mo</a></h3>

<p align="center">
  <a href="https://github.com/Kjanalegt/Star-Trek-Online-Translator/releases">Toutes les versions</a> ·
  <a href="https://www.youtube.com/watch?v=eekPSeSTQIE">Démo en jeu (ancienne version)</a> ·
  <a href="https://github.com/Kjanalegt/Star-Trek-Online-Translator/issues">Signaler un problème</a>
</p>

Le traducteur lit le journal de STO et affiche les répliques en français dans une fenêtre de chat ou en sous-titres par-dessus le jeu. Il ne modifie aucun fichier du jeu. Les dialogues et cinématiques sont pris en charge lorsque STO les écrit dans le journal.

## Première installation

1. **Extrayez le ZIP complet** dans un nouveau dossier. Ouvrez `STO_Live` et double-cliquez sur **`LANCER.exe`**.
2. Cliquez sur **Installer**. Gardez la fenêtre ouverte pendant le téléchargement d’Argos et son test automatique. Comptez environ 105 Mo supplémentaires la première fois.
3. Dans le chat de Star Trek Online, tapez **`/chatlog 1`**, validez et parlez à un PNJ.
4. Si le journal n’est pas détecté, cliquez sur **Localiser chatlog** et choisissez un fichier `chat*.log` dans `Live\logs\GameClient`.
5. Quand **🟢 PRÊT** apparaît, cliquez sur **Start** et lancez un nouveau dialogue.

<p align="center"><img src="images/accueil.png" width="640" alt="Accueil LCARS avec Argos installé, chatlog localisé et bouton Start actif"></p>

> Si vous passez de la v0.67 à LCARS, gardez votre ancien dossier séparé. Vérifiez le moteur sélectionné dans **Réglages → Traduction**. Windows peut avoir conservé votre choix précédent.

## Pendant une mission

- **Affichage** — Passez STO en mode fenêtré sans bordure. Dans **Réglages → Direct**, choisissez la chatbox ou les sous-titres. Déverrouillez les fenêtres pour les déplacer, puis verrouillez-les pour cliquer à travers.
- **Historique de session** — Retrouvez jusqu’à 3 000 répliques par personnage ou mot-clé. Affichez la VO sous le français et exportez les résultats en TXT. **Stop** conserve l’historique jusqu’à la fermeture du logiciel.
- **Badge** — Réduisez le panneau pour jouer. Un clic gauche masque ou affiche les fenêtres, un double-clic les verrouille ou les déverrouille et un clic droit rouvre le panneau. Le raccourci **F2** est facultatif.

<details>
<summary><strong>Voir l’historique bilingue avec des dialogues d’exemple</strong></summary>

![Historique de session avec recherche, texte anglais et export TXT](images/historique.png)

</details>

## Quel moteur choisir ?

| Moteur | Coût et fonctionnement |
| --- | --- |
| **Argos • STO** | Gratuit et sélectionné par défaut à la première installation. Après téléchargement, la traduction se fait sur votre PC. Lexique personnalisable et vouvoiement activé par défaut. |
| **OpenAI** | Facultatif et payant, avec votre propre clé API. Les dialogues à traduire et vos consignes sont envoyés à OpenAI. Le guide est accessible dans **Réglages → Traduction**. |

## Besoin d’aide ?

<details>
<summary><strong>Je ne trouve pas LANCER.exe</strong></summary>

Dans les [fichiers de la version LCARS](https://github.com/Kjanalegt/Star-Trek-Online-Translator/releases/tag/v0.69-LCARS), choisissez **STO-Live-v0.69-LCARS.zip**. Les archives « Source code » et le bouton « Code → Download ZIP » contiennent les sources du dépôt. Le lanceur Windows et Python sont fournis dans le ZIP de la release.

</details>

<details>
<summary><strong>Le voyant est vert, mais rien ne s’affiche</strong></summary>

Un ancien journal peut encore être lisible. Retapez `/chatlog 1` dans STO et parlez à un PNJ. Dans **Réglages → Direct**, cliquez sur **Tester les 5 derniers dialogues**. Vérifiez que le fichier `chat*.log` sélectionné est bien celui que le jeu vient de modifier.

La chatbox affiche aussi les répliques des personnages nommés. Les sous-titres se limitent aux entrées Mission et NPC sans nom. Les textes absents du journal ne peuvent pas être traduits.

Pour arrêter l’enregistrement du journal dans STO, tapez `/chatlog 0`.

</details>

<details>
<summary><strong>Comment signaler une mauvaise traduction ?</strong></summary>

Dans l’historique, activez la VO et copiez uniquement la réplique anglaise et sa traduction. Ajoutez le nom de la mission et le moteur utilisé dans un [signalement](https://github.com/Kjanalegt/Star-Trek-Online-Translator/issues/new). Retirez les informations personnelles et gardez votre clé API privée.

</details>

---

[Guide complet](src/LISEZ-MOI.txt) · [Sources de la v0.69](src/) · [Notes de version](https://github.com/Kjanalegt/Star-Trek-Online-Translator/releases/tag/v0.69-LCARS)

Projet communautaire indépendant, sans affiliation avec Star Trek Online. 🖖
