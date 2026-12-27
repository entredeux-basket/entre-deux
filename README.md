<p align="center">
  <a href="https://entredeux-basket.me/"><img src="docs/banniere.webp" alt="entre-deux : les matchs de ton équipe de basket, dans ton agenda"></a>
</p>

<p align="center">
  <a href="https://entredeux-basket.me/">entre-deux</a> met tous les matchs d'une équipe de basket de
  Wallonie ou de Bruxelles dans ton agenda : championnat, coupe et amicaux. Tu t'abonnes une seule fois,
  dans Google Agenda ou Apple Calendrier. Quand un match est déplacé ou qu'une coupe avance, ton agenda
  se met à jour aussi.
</p>

<p align="center">
  <a href="https://entredeux-basket.me/"><img src="https://img.shields.io/website?url=https%3A%2F%2Fentredeux-basket.me&label=site&up_message=en%20ligne&down_message=hors%20ligne&up_color=c04c00&down_color=3d1c09&labelColor=3d1c09&style=flat-square" alt="État du site"></a>
  <a href="https://github.com/entredeux-basket/entre-deux/actions"><img src="https://img.shields.io/badge/mise%20%C3%A0%20jour-4%20fois%20par%20jour-c04c00?labelColor=3d1c09&style=flat-square" alt="Mise à jour 4 fois par jour"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-AGPL-c04c00?labelColor=3d1c09&style=flat-square" alt="Licence AGPL"></a>
</p>

## Aperçu

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/entredeux-basket/entre-deux/main/docs/demonstration-fixe.webp">
    <img src="docs/demonstration.webp" alt="On cherche BC Fernelmont, on ouvre l'équipe, puis son classement">
  </picture>
</p>

> [!NOTE]
> C'est un projet personnel et non officiel. En cas de doute, vérifiez toujours le
> [site officiel de l'AWBB](https://www.awbb.be/competitions-awbb/).

## Pourquoi ce site

Pour suivre une équipe, il faut retrouver la page son championnat, puis sa coupe, noter les dates et les
salles, et revenir voir à chaque tirage et à chaque match déplacé.

L'AWBB propose déjà [des calendriers auxquels s'abonner](https://www.awbb.be/calendriers-awbb/) : ses
événements, le 3x3, le mini-basket, l'arbitrage et les sélections. Mais il n'y en a rien pour les équipes en soit.

## Ce que le site de l'AWBB ne fait pas (encore)

Presque tout ce que tu vois ici est déjà public. entre-deux le rassemble autour de ton équipe.

### Un agenda par équipe

Chaque équipe a le sien, avec l'heure, la salle et l'adresse. Un match déplacé change de place tout
seul, et le score s'ajoute une fois le match joué. Tu peux t'abonner à autant d'équipes que tu veux.

<img src="docs/agenda.webp" alt="Un mois d'agenda avec les matchs des Dames A et des Messieurs A du BC Fernelmont">

### Le tableau complet des coupes

L'AWBB publie ses coupes sous forme de listes. Ici, tu vois le tableau jusqu'à la finale, avec le
parcours de ton équipe en évidence.

<img src="docs/coupe.webp" alt="Le tableau de la Coupe du Luxembourg Messieurs, des quarts à la finale">

### La saison en un coup d'œil

Le classement, les séries de victoires ou de défaites et les derniers résultats sont sur le même écran.
Pour une coupe, c'est le parcours de l'équipe qui s'affiche.

<img src="docs/saison.webp" alt="Le classement et les cinq derniers matchs des Dames A du BC Fernelmont">

### Tout pour le jour du match

Une fiche par match : la salle et son itinéraire, la couleur des maillots, et les arbitres quand ils
sont publiés. Si un seul match t'intéresse, tu peux n'ajouter que celui-là à ton agenda.

<img src="docs/match.webp" alt="La fiche d'un match avec les maillots, la salle et le lien vers l'agenda">

### Sur ton téléphone aussi

Il n'y a rien à installer et pas de compte à créer. Le site n'a pas de publicité et ne suit pas ses
visiteurs.

<img src="docs/telephone.webp" alt="Le classement, la page d'une équipe et la fiche d'un match sur téléphone">

## S'abonner : comment rajouter l'agenda de l'équipe à son calendrier

1. Ouvre [entredeux-basket.me](https://entredeux-basket.me/) et cherche ton club.
2. Choisis l'équipe, puis clique sur **S'abonner à leur agenda**.
3. Prends **Google** ou **Apple**. Pour une autre application, utilise **Copier le lien**.

**Ton club n'est pas encore suivi ?** Choisis-le quand même sur le site et clique sur
**Demander ce club**. Une demande déjà remplie s'ouvre sur GitHub, tu n'as plus qu'à l'envoyer. Le
club est ajouté automatiquement, en général en quelques minutes. Les clubs déjà suivis sont dans
[cette liste](clubs.toml).

## Bon à savoir

<details>
<summary><b>Pourquoi mon Google Agenda est-il en retard ?</b></summary>
<br>

Google relit les abonnements une à deux fois par jour, et ça ne se règle pas. Apple Calendrier laisse
choisir la fréquence. Pour un changement de dernière minute, regarde plutôt le site.

</details>

<details>
<summary><b>Pourquoi un match de coupe dure-t-il toute une semaine ?</b></summary>
<br>

Sa date n'est pas encore fixée. En attendant, l'AWBB le place au lundi qui précède, à minuit ou à 18 h.
Le site et l'agenda bloquent alors la semaine entière.

</details>

<details>
<summary><b>Que veut dire « à vérifier » à côté d'un amical ?</b></summary>
<br>

La fédération ne dit pas si « Amicaux Seniors » concerne les dames ou les messieurs. Quand deux équipes
portent la même lettre, le match apparaît chez les deux.

</details>

<details>
<summary><b>Pourquoi n'y a-t-il pas d'arbitres pour mon match ?</b></summary>
<br>

Ils n'apparaissent qu'à l'approche du match, et seulement pour les matchs régionaux et ceux du comité de
Namur. Les autres provinces les publient dans des fichiers trop différents.

</details>

<details>
<summary><b>Pourquoi manque-t-il un classement ou un tableau de coupe ?</b></summary>
<br>

Il n'y a pas de classement avant les U14, et certains deuxièmes tours de jeunes n'ont pas de page à eux.
Du côté des coupes, celle de Belgique est publiée autrement, et les poules de la Coupe AWBB sont de
petits championnats. Leurs matchs sont quand même dans l'agenda.

</details>

<details>
<summary><b>Et le 3x3 ?</b></summary>
<br>

Il n'a pas de calendrier par équipe. J'ajoute à la main les dates annoncées, et elles arrivent dans
l'agenda des équipes concernées.

</details>

<details>
<summary><b>Peut-on ajouter le staff et l'effectif d'une équipe ?</b></summary>
<br>

Oui, avec le lien dans l'onglet **À propos** de l'équipe. L'AWBB ne les publie pas, donc c'est au club de
remplir la fiche. Elle est publique et peut sortir dans Google : il faut l'accord des personnes citées.
Pour les équipes de jeunes, seul le staff est affiché.

</details>

## Comment ça marche

Quatre fois par jour, un programme hébergé par GitHub ouvre les pages publiques de l'AWBB et des comités
provinciaux. Il compare avec sa lecture précédente, puis met à jour les agendas et le site. Si une page
est en panne, les derniers matchs connus restent en place. La note en bas de page donne la date de la dernière
lecture.

## Par respect pour l'AWBB

Je ne cherche ni à concurrencer l'AWBB ni à lui nuire. Je serais même ravi de discuter avec elle d'une
place pour cet outil sur son site. Pour me joindre, il suffit de me contacter via contact@entredeux-basket.me ou 
[d'ouvrir une issue](https://github.com/entredeux-basket/entre-deux/issues), je les regarde souvent.

- Le programme ne lit que ce que tout visiteur peut voir, et seulement pour les clubs demandés.
- Il laisse dix secondes entre deux pages, comme le demande `robots.txt`, et ne charge pas les images.
- Il se présente : ses visites indiquent l'adresse de ce dépôt.
- Les noms des arbitres ne sont jamais gardés dans le dépôt, et changent en même temps que chez les comités.

Si l'AWBB préfère que ça s'arrête, une issue suffit.

## La suite

Le site tout comme les équipes elles-même gagnerait beaucoup à montrer ce qui est noté sur les feuilles de match, mais elles ne sont pas en
ligne. C'est une piste à explorer, en réfléchissant d'abord à ce qu'on veut bien partager sur le web et à
ce qui doit rester privé.

Si le site te sert, parles-en à ton club. Plus il est connu, plus il a de chances de rejoindre un jour
celui de l'AWBB.

Une idée ou une erreur à signaler ? [Écris-moi ici](https://github.com/entredeux-basket/entre-deux/issues/new).

## Licence

Le code est sous [licence AGPL](LICENSE). Tu peux l'utiliser et le modifier, à condition de citer
[l'auteur](NOTICE) et de publier ton code sous la même licence, même si tu en fais seulement un site. Pour
d'autres conditions, écris-moi à contact@entredeux-basket.me.

L'entretien du site est décrit [dans cette page](docs/entretien.md).
Les polices [Libre Baskerville](web/fonts/libre-baskerville.LICENSE.txt) et
[Poppins](web/fonts/poppins.LICENSE.txt) sont sous licence OFL.
