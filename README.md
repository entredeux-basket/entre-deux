# entre-deux

Les matchs d'une équipe de basket de l'AWBB dans Google Agenda ou Apple Calendrier, toujours à
jour : championnat, coupe, amicaux et scores. Le site montre aussi le classement, le tableau complet
de chaque coupe et, pour chaque match, la salle, les maillots et les arbitres.

L'AWBB publie les calendriers sur son site, mais ne propose pas de s'y abonner. Il faut donc
retourner voir la page à chaque tirage de coupe et à chaque match déplacé. Ici, on choisit sa
province, son club et son équipe, on ajoute l'agenda une fois, et il suit.

Projet personnel, sans lien avec l'AWBB. En cas de doute, c'est son site qui fait foi.

## Comment ça marche

1. Quatre fois par jour, GitHub Actions lance le programme.
2. Le programme ouvre dans Chrome la page publique de chaque club suivi, sur
   [awbb.be](https://www.awbb.be/competitions-awbb/), et lit le tableau des matchs.
3. Il retrouve l'équipe concernée. « RBC Saint-Hubert A » peut désigner les dames, les messieurs ou
   les U16 : on utilise le nom de la série pour savoir.
4. Il compare avec la lecture précédente, gardée dans `data/`. Un match déplacé conserve son
   identifiant, donc l'agenda corrige l'événement au lieu d'en ajouter un deuxième.
5. Il lit en entier les coupes que jouent ces clubs et reconstitue le tableau, que l'AWBB ne publie
   que sous forme de liste. Une équipe qui réapparaît a gagné son match précédent.
6. Avec le temps qui reste, il lit les classements, puis les couleurs des maillots et les adresses des
   salles, qui n'apparaissent qu'en ouvrant un match.
7. Il écrit un fichier `.ics` par équipe et les pages web.

Un push sur le dépôt ne relit rien : il remet seulement le site en ligne, en une minute environ, avec les
matchs de la dernière lecture. Pour lire tout de suite, il y a **Actions > Agendas > Run workflow**.

Si la page de l'AWBB est en panne ou change de forme, les agendas gardent les derniers matchs
connus. GitHub envoie un e-mail au propriétaire du dépôt si la page a changé, ou si elle ne répond plus
depuis un jour.

## Installer sa propre version

1. Copier ce dépôt avec **Fork**, puis activer les issues dans **Settings > General**.
2. Dans **Settings > Pages**, choisir **GitHub Actions** comme source.
3. Dans l'onglet **Actions**, autoriser les workflows, ouvrir **Agendas** et cliquer sur
   **Run workflow**.

Le site apparaît sur `https://<compte>.github.io/entre-deux/`. Les premières lectures prennent une
vingtaine de minutes. Les classements, les maillots et les adresses arrivent petit à petit, en un ou
deux jours. Ensuite, une lecture dure quelques minutes.

## Changer les couleurs

Tout se passe dans `theme.toml`. On y colle l'adresse d'une palette de [coolors.co](https://coolors.co),
puis on dit quelle couleur va où, par son numéro dans la palette :

```toml
palette = "https://coolors.co/fdc88f-c04c00-933a05-fef2dd-3d1c09"
gradient = false    # true pour un mur en dégradé

[colours]
wall = 1    # le mur
card = 2    # le petit carré et les bulles choisies
panel = 3   # le grand carré
light = 4   # la lumière de la fenêtre et les bulles
text = 5    # le texte sur le mur
```

Pour essayer avant de choisir, il y a **Essayer d'autres couleurs** en bas du site. Rien ne change
pour les autres visiteurs, et un bouton copie les lignes à mettre dans `theme.toml`.

La palette donne les teintes, et `style.css` règle la clarté de chacune. Le texte reste donc lisible
avec n'importe quelles couleurs, y compris en mode sombre.

## Suivre un autre club

Le plus simple est de le choisir sur le site et de cliquer sur **Demander ce club**. Une issue déjà
remplie s'ouvre, il suffit de l'envoyer. L'ajout est automatique pour ceux qui peuvent écrire dans
le dépôt. Les demandes des autres restent ouvertes, et le propriétaire peut les accepter avec **Actions > Agendas > Run workflow**, en indiquant le nom du club.

Pour ne plus suivre un club, il faut retirer ses lignes de `clubs.toml`.

## Ajouter le staff et l'effectif d'une équipe

L'AWBB ne publie pas les effectifs. Sur le site, l'onglet **À propos** d'une équipe a un lien qui crée le
bon fichier sur GitHub, par exemple `teams/bc-fernelmont/dames-a.toml` :

```toml
season = "2026-2027"

[[staff]]
role = "Coach"
name = "..."

[[players]]
number = 7
name = "..."
position = "Meneuse"
```

Une fiche n'est montrée que pendant sa saison. Le site et le dépôt sont publics, donc il faut l'accord
des personnes citées. Pour les équipes de jeunes, seul le staff est affiché, même si le fichier contient
des joueurs.

## Sur son ordinateur

Il faut Python 3.11 ou plus récent, et Google Chrome.

```sh
pip install -r requirements.txt
python -m entredeux                     # lit les clubs suivis et construit le site dans dist/
python -m entredeux --add "RBC Ciney"   # suit un club de plus
python -m entredeux --offline           # reconstruit le site sans rien lire
python -m http.server -d dist           # l'ouvre sur http://localhost:8000
```

Les tests utilisent une copie locale de la page, ils ne contactent jamais l'AWBB :

```sh
pip install pytest ruff
pytest
```

## Bon à savoir

- **Google Agenda est lent.** Il relit les abonnements une à deux fois par jour, sans réglage
  possible. Apple Calendrier laisse choisir la fréquence.
- **Les amicaux sont parfois ambigus.** La fédération ne dit pas si « Amicaux Seniors » concerne les
  dames ou les messieurs. Quand deux équipes portent la même lettre, le match apparaît chez les deux
  avec la mention « à vérifier ».
- **Une date de coupe peut être provisoire.** Tant qu'un match n'est pas fixé, l'AWBB le place au
  lundi qui précède, à minuit ou à 18 h. Le site et l'agenda indiquent alors la semaine entière.
- **Certaines coupes n'ont pas de tableau.** La Coupe de Belgique est publiée autrement, et les
  poules de la Coupe AWBB sont de petits championnats. Leurs matchs sont bien dans l'agenda.
- **Une lecture peut échouer sans raison visible.** GitHub prête une machine différente à chaque fois, et
  le site de l'AWBB ne répond pas à certaines d'entre elles. Le programme n'insiste pas et réessaie à la
  lecture suivante. Le bas de page donne la date de la dernière lecture réussie.
- **Tous les arbitres ne sont pas connus.** Les noms viennent de la page des désignations du comité de
  Namur et du fichier de l'AWBB pour les matchs régionaux. Ils n'apparaissent qu'à l'approche du match.
  Les autres provinces utilisent des fichiers trop différents.
- **« Pour toi » reste dans le navigateur.** Le site n'a pas de serveur, donc il ne compte pas les visites
  de tout le monde. Il retient seulement les clubs ouverts sur cet appareil.
- **Un classement peut manquer.** Certains deuxièmes tours de jeunes n'ont pas de page à eux, et il n'y a
  pas de classement avant les U14.
- **Le 3x3 n'a pas de calendrier par équipe.** Les dates annoncées sont notées à la main dans
  `events.toml`.
- **GitHub endort les dépôts inactifs.** Après 60 jours sans changement, par exemple en été, il
  suspend la lecture automatique. Un bouton dans l'onglet **Actions** la relance.

## Par respect pour l'AWBB

Le programme ne lit que ce que tout visiteur peut voir. Il laisse dix secondes entre deux pages,
comme le demande leur `robots.txt`, ne charge pas les images et indique l'adresse de ce dépôt dans
ses visites. Il n'ouvre que les clubs que quelqu'un a choisis, et ne relit une coupe ou un classement
que lorsqu'un match a dû se jouer, ou une fois par semaine. Il n'ouvre un match que pour un maillot ou
une salle qu'il ne connaît pas encore.

Les comités remplacent les noms des arbitres au fil des semaines. Le site fait pareil. D'une lecture à
l'autre, ces noms restent dans le cache de GitHub Actions, jamais dans le dépôt.

Si l'AWBB préfère que ça s'arrête, une issue suffit.

## Dans le code

| Fichier | Rôle |
| --- | --- |
| `entredeux/awbb.py`, `read_*.js` | Ouvrir les pages et lire ce qu'elles montrent |
| `entredeux/matches.py` | Comparer avec la lecture précédente |
| `entredeux/teams.py` | Attribuer chaque match à la bonne équipe |
| `entredeux/cups.py` | Reconstituer le tableau des coupes |
| `entredeux/rankings.py` | Suivre les classements |
| `entredeux/sheets.py` | Retenir les maillots et les adresses |
| `entredeux/referees.py` | Trouver les arbitres de la semaine |
| `entredeux/squads.py` | Lire les fiches d'équipe de `teams/` |
| `entredeux/ics.py` | Écrire les agendas |
| `entredeux/theme.py` | Lire la palette |
| `entredeux/website.py` | Construire le site |
| `web/app.js` | Passer de l'accueil à une équipe, et montrer ses matchs |
| `web/home.js` | Choisir ou chercher un club |
| `web/water.js` | Animer les bulles |
| `web/shirts.js`, `tools/shirt.py` | Teindre les maillots, et dessiner celui qui sert de modèle |

Code sous [licence MIT](LICENSE). Les polices sont sous licence OFL :
[Libre Baskerville](web/fonts/libre-baskerville.LICENSE.txt) pour les titres et
[Poppins](web/fonts/poppins.LICENSE.txt) pour le reste.
