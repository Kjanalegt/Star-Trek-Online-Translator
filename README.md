# STO Live Translator · v0.75

**Suivez les dialogues de Star Trek Online en français pendant que vous jouez.** L’outil lit le journal de discussion du jeu et affiche les traductions dans une fenêtre superposée. Argos fonctionne sur votre PC, gratuitement et sans clé API.

**[Télécharger la dernière version pour Windows x64](https://github.com/Kjanalegt/Star-Trek-Online-Translator/releases/latest)**

<!-- VIDEO : remplacer la ligne suivante par le lien de la démonstration -->
**Vidéo : à venir**

## Premier lancement

1. Dans les fichiers de la publication, téléchargez **STO-Live-v0.75.zip** et utilisez **Extraire tout**.
2. Ouvrez **LANCER.exe**, puis cliquez sur **Installer**. Python est inclus. Le premier téléchargement d’Argos nécessite une connexion et environ 105 Mo.
3. Dans le chat de STO, envoyez `/chatlog 1` puis parlez à un PNJ.
4. Si nécessaire, cliquez sur **Localiser chatlog** et choisissez le fichier `chat*.log` le plus récent dans `Live\logs\GameClient`.
5. Quand **Prêt** passe au vert, cliquez sur **Start** et lancez un nouveau dialogue.

Le guide illustré **TUTORIEL.html** est inclus dans le ZIP et s’ouvre hors ligne. Vous pouvez aussi le retrouver dans **Réglages → À lire avant**.

## En jeu

- **Chatbox** avec noms des PNJ en évidence et fondu facultatif après 1 à 300 secondes.
- **Sous-titres** pour les dialogues sans nom.
- **Filtres** pour certains bavardages et annonces de compétences.
- **Français STO** avec vouvoiement et lexique personnalisable.
- **Historique de session** avec recherche, VO et export TXT.

Utilisez le mode fenêtré sans bordure. Déverrouillez les fenêtres pour les déplacer, puis verrouillez-les pour laisser passer les clics. Un clic droit sur le badge rouvre le panneau.

## Ce qui peut être traduit

STO Live traite les entrées NPC et Mission présentes dans le chatlog. Les menus, les textes absents du journal et certaines cinématiques restent hors de portée. Le logiciel fonctionne sans OCR et ne modifie aucun fichier du jeu. La traduction automatique peut faire des erreurs.

## Données et mise à jour

Argos traduit localement après installation. OpenAI est facultatif et payant, avec votre propre clé. Si ce moteur est sélectionné, le texte à traduire et les consignes sont envoyés au service.

Extrayez chaque nouvelle version dans un dossier séparé. Les préférences Windows sont partagées entre versions. Vérifiez le moteur actif avant de jouer. Pour arrêter l’écriture du journal dans STO, envoyez `/chatlog 0`.

Pour signaler une erreur, joignez uniquement la VO et la traduction concernées, après avoir retiré les données personnelles.

---

**Projet solo de Kjanalegt** · Outil indépendant, non officiel et sans affiliation avec Star Trek Online.
