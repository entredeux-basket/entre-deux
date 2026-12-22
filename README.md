# entre-deux

Les matchs d'une équipe de basket de l'AWBB dans Google Agenda ou Apple Calendrier, toujours à
jour : championnat, coupe, amicaux et scores.

![Le site, ouvert sur la P1 Dames de Fernelmont](docs/site.png)

L'AWBB publie les calendriers sur son site, mais ne propose pas de s'y abonner. Il faut donc
retourner voir la page à chaque tirage de coupe et à chaque match déplacé. Ici, on choisit sa
province, son club et son équipe, on s'abonne une fois, et l'agenda suit.

Projet personnel, sans lien avec l'AWBB. En cas de doute, c'est son site qui fait foi.

## Comment ça marche

Il n'y a pas de serveur, GitHub fait tout le travail.

1. Quatre fois par jour, GitHub Actions lance le programme.
2. Le programme ouvre dans Chrome la page publique de chaque club suivi, sur
   [awbb.be](https://www.awbb.be/competitions-awbb/), et lit le tableau des matchs.
3. Il retrouve l'équipe concernée. « BC Fernelmont A » peut désigner les dames, les messieurs ou
   les U16 : c'est le nom de la série qui tranche.
4. Il compare avec la lecture précédente, gardée dans `data/`. Un match déplacé conserve son
   identifiant, donc l'agenda corrige l'événement au lieu d'en ajouter un deuxième.
5. Il écrit un fichier `.ics` par équipe et la page web. GitHub Pages met le tout en ligne.

Si la page de l'AWBB est en panne ou change de forme, les agendas gardent les derniers matchs
connus et GitHub envoie un e-mail au propriétaire du dépôt.

## Installer sa propre version

1. Copier ce dépôt avec **Fork**, puis activer les issues dans **Settings > General**.
2. Dans **Settings > Pages**, choisir **GitHub Actions** comme source.
3. Dans l'onglet **Actions**, autoriser les workflows, ouvrir **Agendas** et cliquer sur
   **Run workflow**.

Le site apparaît quelques minutes plus tard sur `https://<compte>.github.io/entre-deux/`.

## Suivre un autre club

Le plus simple est de le choisir sur le site et de cliquer sur **Ajouter ce club**. Une issue déjà
remplie s'ouvre, il suffit de l'envoyer. L'ajout est automatique pour le propriétaire du dépôt et
ses collaborateurs. Les demandes des autres restent ouvertes, et le propriétaire peut les accepter
avec **Actions > Agendas > Run workflow**, en indiquant le nom du club.

Pour ne plus suivre un club, il faut retirer ses lignes de `clubs.toml`.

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
- **Le 3x3 n'a pas de calendrier par équipe.** Les dates annoncées sont notées à la main dans
  `events.toml`.
- **GitHub endort les dépôts inactifs.** Après 60 jours sans changement, par exemple en été, il
  suspend la lecture automatique. Un bouton dans l'onglet **Actions** la relance.

## Par respect pour l'AWBB

Le programme ne lit que ce que tout visiteur peut voir. Il laisse dix secondes entre deux pages,
comme le demande leur `robots.txt`, ne charge pas les images et indique l'adresse de ce dépôt dans
ses visites. Il n'ouvre que les clubs que quelqu'un a choisis. Si l'AWBB préfère que ça s'arrête, une
issue suffit.

## Dans le code

| Fichier | Rôle |
| --- | --- |
| `entredeux/awbb.py`, `read_matches.js` | Ouvrir les pages et lire les tableaux |
| `entredeux/matches.py` | Comparer avec la lecture précédente |
| `entredeux/teams.py` | Attribuer chaque match à la bonne équipe |
| `entredeux/ics.py` | Écrire les agendas |
| `entredeux/website.py`, `web/` | Construire le site |

Code sous [licence MIT](LICENSE). La police Encode Sans est sous
[licence OFL](web/fonts/LICENSE).
