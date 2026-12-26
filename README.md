
<p align="center">
  <img src="web/icon.svg" width="200" height="200"> </img>
</p>
<p align="center">
    <img alt="Website" src="https://img.shields.io/website?down_color=red&down_message=offline&label=Status%20&style=for-the badge&up_color=green&up_message=online&url=https%3A%2F%2Fentredeux-basket.me">
</p>

# entre-deux: Ajoute ton équipe préférée de Wallonie à ton calendrier

[entre-deux](https://entredeux-basket.me/) permet d'ajouter tous les matchs d'une équipe de basket 
de l'AWBB dans Google Agenda ou Apple Calendrier, toujours à jour : championnat, coupe, amicaux et
scores. Le site montre aussi le classement, le tableau complet de chaque coupe et, pour chaque
match, la salle, les maillots et les arbitres (ce qui est accessible pour l'instant sur le site de l'AWBB).

Le site répond à une problématique: l'AWBB propose des calendriers auxquels on peut s'abonner via
Google ou Apple : Événements AWBB, 3x3, Arbitrage ou date de détection/sélection AWBB. Mais rien 
pour les équipes de basket en elle-même. Il faut donc retrouver le championnat dans lequel elle 
joue, retrouver la coupe dans laquelle elle joue et noter les prochains matchs pour trouver où sera
jouer ce dernier. De plus il faut régulièrement check la page à chaque tirage de coupe et à 
chaque match déplacé. Cet outil permet de faire tout ça de façon automatisée et accessible depuis votre agenda digital préféré (Google ou Apple).

Ceci est un projet personnel, motivé par l'absence de réels outils pour le suivi d'une équipe en 
Wallonie. Tout est mis à jour 4 fois par jour mais en cas de doute, vérifiez sur le site officiel. 

Ce site pourrait être grandement amélioré si les données inscrites sur les feuilles de matchs se 
retrouvaient en ligne. C'est une voie à explorer pour la suite tout en réfléchissant à ce qu'on
veut bien partager sur le web et ce qu'on veut garder privée et donc hors internet.

<p align="center">
  <img src="docs/illustration_accueil.png" width="32%" alt="Photo 1">
  <img src="docs/illustration_avenir.png" width="32%" alt="Photo 2">
  <img src="docs/illustration_coupe.png" width="32%" alt="Photo 3">
</p>

## Comment ça marche

1. Quatre fois par jour, GitHub Actions lance le programme.
2. Le programme ouvre dans Chrome la page publique de chaque club suivi, sur
   [awbb.be](https://www.awbb.be/competitions-awbb/), et lit le tableau des matchs.
3. Il retrouve l'équipe concernée.
4. Il compare avec la lecture précédente, gardée dans `data/`.
5. Il lit en entier les coupes que jouent ces clubs et reconstitue le tableau, que l'AWBB ne publie
   que sous forme de liste.
6. Avec le temps qui reste, il lit les classements, puis les couleurs des maillots et les adresses des
   salles.
7. Il écrit un fichier `.ics` par équipe et les pages web.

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

## Suivre un autre club

Le plus simple est de le choisir sur le site et de cliquer sur **Demander ce club**. Une issue déjà
remplie s'ouvre, il suffit de l'envoyer. L'ajout est automatique pour ceux qui peuvent écrire dans
le dépôt. Les demandes des autres restent ouvertes, et le propriétaire peut les accepter avec **Actions > Agendas > Run workflow**, en indiquant le nom du club.

## Ajouter le staff et l'effectif d'une équipe

L'AWBB ne publie pas les effectifs. Sur le site, l'onglet **À propos** d'une équipe a un lien qui crée le
bon fichier sur GitHub, par exemple `teams/bc-blabla/dames-a.toml` :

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
des personnes citées. Pour les équipes de jeunes, seul le staff sera affiché, même si le fichier contient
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

Je ne cherche pas à concurrencer ou nuire à l'AWBB au contraire, je serais ravi d'être contacté pour
promouvoir et discuter d'une futur cohabitation de cet outil sur le site de l'AWBB. Pour me contacter
soit vous trouvez mon identité en bidouillant sur GitHub et via vos contacts, soit vous pouvez passer 
par les "Issues" de GitHub que je regarde fréquemment. Voici une liste de ce qui est mis en place pour 
respecter au mieux les conditions d'utilisation du site.

Le programme ne lit que ce que tout visiteur peut voir. Il laisse dix secondes entre deux pages,
comme le demande `robots.txt`, ne charge pas les images et indique l'adresse de ce dépôt dans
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
