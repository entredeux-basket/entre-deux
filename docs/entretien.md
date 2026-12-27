# Entretien

Un aide-mémoire pour s'occuper d'[entre-deux](../README.md).

## Suivre un club de plus

Une demande envoyée depuis le site arrive dans les issues, avec un titre du type « Ajouter RBC Ciney ».

Le club est ajouté tout seul, trois demandes à la fois, et l'issue se ferme quand il est en ligne. Pour en
ajouter un sans issue : **Actions > Agendas > Run workflow**, avec son nom exact.

Ces ajouts ne lisent que les nouveaux clubs. Les autres attendent la prochaine lecture complète.

## Suivre beaucoup de clubs

Une lecture prend une douzaine de secondes par club, presque toutes passées à attendre : les sites
demandent dix secondes entre deux pages. Elle s'arrête après 40 minutes, soit environ 200 clubs. Ceux qui
restent passent en premier la fois suivante. Ces limites sont au début de `entredeux/__main__.py`.

## Quand quelque chose coince

- **Une lecture a échoué.** GitHub prête une machine différente à chaque fois, et le site de l'AWBB ne
  répond pas à certaines d'entre elles. Le programme réessaie à la lecture suivante. GitHub n'envoie un
  e-mail que si la page a changé, ou si elle ne répond plus depuis un jour.
- **Plus rien ne se met à jour.** Après 60 jours sans changement, par exemple en été, GitHub suspend la
  lecture automatique. Un bouton dans l'onglet **Actions** la relance.
- **Il manque des classements, des maillots ou des adresses.** Ils sont lus avec le temps qui reste, et
  arrivent en un ou deux jours pour un nouveau club.

## Ce qui se règle à la main

| Fichier | Contenu |
| --- | --- |
| `clubs.toml` | Les clubs suivis |
| `events.toml` | Les dates sans match, comme les journées de 3x3 |
| `theme.toml` | La palette du site |
| `teams/<club>/<équipe>.toml` | Le staff et l'effectif d'une équipe |

L'onglet **À propos** d'une équipe a un lien qui crée sa fiche au bon endroit. Elle ressemble à ça :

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

Une fiche n'est montrée que pendant sa saison. Pour les équipes de jeunes, seul le staff est affiché, même
si le fichier contient des joueurs. Comme le dépôt est public, mieux vaut ne pas les y mettre du tout.

## Sur son ordinateur

Il faut Python 3.11 ou plus récent, et Google Chrome.

```sh
pip install -r requirements.txt
python -m entredeux                     # lit les clubs suivis et construit le site dans dist/
python -m entredeux --add "RBC Ciney"   # suit un club de plus
python -m entredeux --only-new          # ne lit que les clubs jamais lus
python -m entredeux --offline           # reconstruit le site sans rien lire
python -m http.server -d dist           # l'ouvre sur http://localhost:8000
```

Les tests travaillent sur une copie de la page et ne contactent jamais l'AWBB :

```sh
pip install pytest ruff
pytest
```

## Refaire l'animation du README

L'animation est un vrai passage sur le site, filmé image par image. Ce qu'on y voit est écrit dans la
fonction `tour` de `tools/demo.py` : où cliquer, quoi taper, combien de temps attendre. Après un
changement :

```sh
python -m entredeux --offline
python tools/demo.py
```

Le programme remplace `docs/demonstration.webp`, et `docs/demonstration-fixe.webp` pour ceux qui ont
coupé les animations.

## Repartir d'une copie

1. Copier le dépôt avec **Fork**, puis activer les issues dans **Settings > General**.
2. Dans **Settings > Pages**, choisir **GitHub Actions** comme source.
3. Dans l'onglet **Actions**, autoriser les workflows, ouvrir **Agendas** et cliquer sur **Run workflow**.

Les premières lectures prennent une vingtaine de minutes, les suivantes quelques minutes.
