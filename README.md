# Le Finisseur — Guild Wars 2

🇫🇷 Français · [🇬🇧 English](README.en.md)

Outil gratuit pour la communauté **Guild Wars 2** : à partir de votre clé API (lecture seule), il liste **tous vos succès en cours**, classés par proximité de la fin, pour décider quoi terminer en priorité.

## Ce que fait l'outil

- Analyse tous les succès entamés (pas seulement ceux qui donnent des apparences).
- Calcule une **priorité de 0 à 100** (progression, quantité restante, points de succès, récompenses, coût) dont **vous réglez la pondération** dans le rapport.
- Affiche le **prochain palier**, les **AP restants** et les **récompenses** (objets, titres, points de maîtrise, pièces).
- Liste les **éléments manquants** des collections et estime leur **coût pour finir** (prix d'achat immédiat au Comptoir, y compris pour les apparences et les minis).
- Onglets **Tous / JcE / JcJ / McM / Panthéon** (Panthéon des Hauts Faits, avec deux sections séparées comme en jeu : « Monuments : Guild Wars 2 » pour GW2 → GW3 et « Monuments : Guild Wars » pour GW1 → GW2) et filtres : recherche, catégorie, sous-catégorie, progression minimale, coût maximum, avec récompense, points de maîtrise, répétables, favoris, masqués.
- **Favoris et masqués** mémorisés dans votre navigateur.
- **Récompenses illustrées** : icône des objets (contour selon la rareté), titres (couronne officielle du jeu, également affichée à côté du nom du succès), points de maîtrise (icône officielle de chaque région), pièces comme dans le Dénicheur, et **infobulle au survol** d'un objet (description, bonus, rareté, type, niveau, prix au Comptoir).
- **Liens wiki** : le nom du succès ouvre le wiki de votre langue, et un petit lien **EN ↗** (ou FR ↗) ouvre l'autre wiki, pratique quand la page française n'existe pas. Pour les succès du Panthéon d'origine (GW1 → GW2), le lien anglais mène directement à la page « Title » du wiki, à l'ancre du titre (par exemple `Title#Chosen`).
- **Affichage réglable** : nombre de colonnes (Auto, 1 à 4), mémorisé.
- Rapport **HTML autonome** (un seul fichier), avec **export CSV** intégré, thème sombre/clair automatique et interface **français / anglais**, dans le même style que [Le Dénicheur](https://github.com/BaderasFR/gw2-cheap-unlocks).

## Utilisation rapide (Windows)

1. Téléchargez `LeFinisseur.exe` dans la page [Releases](../../releases/latest).
2. Créez une clé API sur <https://account.arena.net/applications> avec les permissions **`account`** et **`progression`**.
3. Double-cliquez sur `LeFinisseur.exe`, choisissez la langue, collez la clé : le rapport s'ouvre dans votre navigateur.

> **Windows SmartScreen / antivirus :** l'exécutable n'est pas signé, Windows peut afficher « Windows a protégé votre ordinateur ». Cliquez sur *Informations complémentaires* puis *Exécuter quand même*. Le code source est entièrement public dans ce dépôt, et l'exécutable est construit automatiquement par GitHub Actions à partir de ce code.

La première exécution est plus longue (construction des caches, 1 à 3 minutes si des collections d'apparences sont à chiffrer). Les suivantes sont rapides.

## 🔐 Sécurité de la clé API

- La clé est en **lecture seule** et n'est **jamais enregistrée** par l'outil ni écrite dans le rapport.
- Ne la collez **jamais** dans un message public, un chat ou une vidéo. Si elle a été exposée, supprimez-la sur le site d'ArenaNet et créez-en une nouvelle.
- La saisie est **visible** pour que le collage fonctionne dans la console Windows : ne montrez pas votre écran à ce moment.
- Le rapport HTML ne contient pas votre clé, mais il **reflète votre compte** : évitez de le partager tel quel.

## Ligne de commande (Python 3.8+, sans dépendance)

```powershell
python gw2_nearly_done.py                          # mode interactif
python gw2_nearly_done.py --lang en --csv
$env:GW2_API_KEY = "votre_clé"; python gw2_nearly_done.py --no-open
```

| Option | Effet |
|---|---|
| `--lang fr\|en` | Langue de l'interface, des noms et des messages |
| `--key CLÉ` | Clé API (sinon variable `GW2_API_KEY`, sinon saisie) |
| `--output FICHIER` | Fichier HTML de sortie |
| `--csv` | Écrit aussi un CSV horodaté |
| `--modes pve` (ou `pvp`, `wvw`, `hom`) | Onglet affiché au départ (sinon « Tous ») |
| `--include-repeatable` | Afficher les répétables par défaut |
| `--include-resets` | Inclure quotidiens, hebdomadaires, mensuels |
| `--include-uncategorized` | Garder les succès sans catégorie (sous-catégorie « ? », exclus par défaut) |
| `--include-historical` | Garder les catégories « Historique », « Saisons JcJ d'héritage » et « Événements bonus » (exclues par défaut) |
| `--wvw-cat NOM` / `--pvp-cat NOM` / `--hom-cat NOM` | Forcer une catégorie en McM / JcJ / Panthéon (répétable) |
| `--no-prices` | Ne pas interroger le Comptoir (pas de coûts) |
| `--no-skin-prices` | Ne pas chiffrer les apparences (évite l'index) |
| `--cost-max-items N` | Chiffrer les collections avec au plus N éléments manquants (100) |
| `--max-bits N` | Éléments manquants listés par succès (15) |
| `--refresh` | Reconstruire les caches |
| `--cache-dir DOSSIER` | Dossier des fichiers de cache |
| `--no-open` | Ne pas ouvrir le navigateur |
| `--version` | Afficher la version |

## Comment est calculée la priorité

Moyenne pondérée, de 0 à 100, de cinq critères : **progression** (%), **peu à faire** (échelle logarithmique de la quantité restante), **AP restants** (plafonnés à 10), **récompense** (objet, titre ou maîtrise) et **faible coût**. Poids par défaut : 60 / 20 / 15 / 5 / 0. Ils se règlent dans le panneau « Pondération du score » et sont mémorisés.

## Fichiers créés (à côté du programme)

- `gw2_finisseur.html` : le rapport (écrasé à chaque lancement ; gardez ce nom pour conserver vos favoris).
- `gw2_finisseur_cache_fr.json` / `_en.json` : données quasi statiques, **14 jours** (les deux langues sont utilisées pour les liens wiki). Les prix sont toujours récupérés frais.
- `gw2_finisseur_skins.json` : index apparence → objets du Comptoir, **30 jours**.

Tous peuvent être supprimés sans risque.

## Limites connues

- **Coût estimé :** prix d'achat immédiat au Comptoir, sans craft ni inventaire. Les éléments non échangeables (et les apparences de la boutique à gemmes, dont l'API ne donne pas le lien avec un objet) ne sont pas chiffrés.
- **Catégories :** l'API ne fournit pas d'« extension » ; le premier filtre (catégories) utilise les groupes de succès renvoyés par l'API, qui correspondent souvent aux extensions, et le second (sous-catégories) leurs catégories.
- **JcE / JcJ / McM / Panthéon :** le classement suit les catégories du jeu : JcJ = succès de la catégorie « Joueur contre joueur », McM = ceux de « Monde contre monde », Panthéon = les deux catégories « Monuments », tout le reste = JcE. Le drapeau `Pvp` de l'API n'est pas utilisé, car il mélange des succès. Si une catégorie est mal classée, utilisez `--wvw-cat`, `--pvp-cat` ou `--hom-cat`, ou ouvrez une *issue*. Le Panthéon contient uniquement les catégories « Monuments : Guild Wars » et « Monuments : Guild Wars 2 » ; les objectifs du Panthéon (Fondamentaux, JcJ, McM) restent dans les onglets PvE / JcJ / McM, comme les succès normaux. Un succès présent dans plusieurs catégories est classé dans sa catégorie normale. Les nouvelles catégories du Panthéon prévues en 2027 sont prises en compte automatiquement : si un succès n'a pas de catégorie connue, l'index est mis à jour (au plus toutes les 6 heures). Après une mise à jour du jeu qui modifie des objectifs, lancez avec `--refresh`.
- **« Historique », « Saisons JcJ d'héritage » et « Événements bonus » :** ces catégories (succès qui ne peuvent plus être terminés ou qui sont temporaires) sont exclues entièrement par défaut.

## Dépannage

- **« clé API refusée » :** vérifiez les permissions `account` et `progression`, et recopiez la clé en entier.
- **Rapport vide :** aucun succès entamé ne correspond aux filtres, ou la progression minimale est trop haute.
- **Icônes absentes :** elles se chargent depuis les serveurs du jeu, il faut une connexion internet.
- **Construire l'exécutable (optionnel) :** double-cliquez sur `build_exe.bat` (Python 3.12 recommandé). L'exécutable officiel est déjà construit par GitHub à chaque release.

## Licence

[MIT](LICENSE). Projet de fan, non affilié à ArenaNet ni à NCSOFT. Guild Wars 2 est une marque d'ArenaNet.
