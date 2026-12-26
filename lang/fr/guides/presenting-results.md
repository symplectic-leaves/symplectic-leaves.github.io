Un article peut contenir d'excellents résultats et rester difficile à lire à cause de leur présentation. La structure n'est pas un décor. Elle dit au lecteur ce qui compte, où le trouver et ce qu'il peut sauter.

## Les sections {#sections}

- **Peu de sections, chacune avec un seul rôle.** Un article de recherche typique a une introduction, des préliminaires, deux à quatre sections de résultats, et parfois une section d'exemples. Un article court peut se contenter de trois sections en tout.
- **Nommez les sections d'après les objets ou les outils** : « Graded modules and their duals », « The blow-up groupoid », « A spectral sequence ». N'intitulez pas une section « Proof of Theorem A ». Le titre doit dire de quoi parle la section.
- **Ouvrez chaque section par son but.** Une ou deux phrases : « In this section, we construct… The main result is Proposition 3.5, which is the key input in the proof of Theorem B. » Le lecteur sait aussitôt pourquoi la section est là.

## Théorème, proposition, lemme, corollaire {#theorem-proposition-lemma-corollary}

Servez-vous de ces environnements comme d'une hiérarchie, non comme d'un ornement.

- **Theorem** pour les résultats principaux de l'article, ceux qu'annonce l'introduction. En général, deux à quatre par article.
- **Proposition** pour les résultats importants qui ne sont pas les principaux.
- **Lemma** pour les étapes techniques utilisées dans les preuves.
- **Corollary** pour les conséquences directes d'un théorème ou d'une proposition.
- **Remark** et **Example** pour les commentaires et les illustrations dont les preuves ne se servent pas.

Si tout résultat est un théorème, plus rien ne ressort. Un fait standard ou facile n'a besoin d'aucun environnement : énoncez-le dans le texte, en une phrase, avec une courte justification.

**Les résultats de la littérature se citent, ils ne s'énoncent pas de nouveau.** Si vous utilisez un résultat connu, écrivez « by \[8, Theorem 2.1\], the map is an isomorphism ». N'en faites pas « Proposition 2.3 (\[8\]) », et ne le redémontrez pas. Gardez l'article centré sur ce qui est nouveau.

## Rédiger les preuves {#writing-proofs}

- **De la prose continue.** Rédigez les preuves en paragraphes liés, non en « Step 1, Step 2, Step 3 ». Si une preuve est longue, découpez-la en lemmes aux énoncés clairs : celle du théorème devient alors courte et lisible.
- **Annoncez la stratégie.** Pour une longue preuve, la première phrase dit comment elle se déroule : « We argue by induction on the length », « The proof reduces to the case of a point, which we treat with a local model ».
- **Rendez les preuves principales faciles à trouver.** Quand la preuve d'un théorème principal arrive bien après son énoncé, donnez-lui un titre visible, en gras : **Proof of Theorem B.** Celui qui la cherche doit la trouver en quelques secondes.
- **Soyez exact sur ce que vous utilisez.** Chaque étape doit être justifiée par une référence précise : une équation antérieure, un lemme numéroté ou une citation exacte.

## Les équations hors texte {#displayed-equations}

- **Sortez du texte les équations importantes.** Centrez les formules clés sur leur propre ligne. Les formules dans le texte doivent être courtes.
- **Ne numérotez que ce que vous citez.** Une équation n'a besoin d'un numéro que si le texte y renvoie plus loin. Sans numéros inutiles, la page est plus nette.
- **Ponctuez les équations.** Une équation hors texte fait partie d'une phrase. Terminez-la par une virgule ou un point quand la phrase le demande.
- **Alignez les calculs sur plusieurs lignes** sur le symbole de relation, pour que le lecteur suive la chaîne d'égalités.

## Les notations {#notation}

- Introduisez si possible toutes les notations au même endroit, en général dans les préliminaires.
- Employez les symboles habituels pour les objets habituels. Prenez des lettres simples ($U$, $V$, $W$ pour des ouverts, $f$, $g$ pour des applications) et gardez les alphabets plus rares pour des objets de nature vraiment différente.
- N'employez jamais le même symbole pour deux choses, et ne changez jamais le symbole d'un objet au milieu de l'article.

## Les figures {#figures}

Une figure est souvent le moyen le plus rapide d'expliquer une construction. Gardez des légendes courtes, d'une ligne si possible, et mettez l'explication dans le texte qui renvoie à la figure. Utilisez les mêmes couleurs et les mêmes conventions dans toutes les figures.

## La longueur {#length}

La clarté vaut bien quelques pages. Un article de 20 pages qu'un rapporteur lit en un après-midi vaut mieux qu'un article de 12 pages qu'il met une semaine à déchiffrer. Ne condensez pas au point de perdre le lecteur.

## Les habitudes LaTeX que les éditeurs remarquent {#latex-habits-that-editors-notice}

- **Prenez une classe standard** (par exemple `amsart` en mathématiques) et celle de la revue seulement à la fin, une fois l'article accepté.
- **Écrivez les renvois avec leur nom** : `Lemma~\ref{...}` ou `Lemma \ref{...}`. Évitez les extensions qui posent problème sur arXiv. Vérifiez que le source y compile avant de soumettre.
- **Donnez des étiquettes parlantes ou stables**, et ne réutilisez jamais la même.
- **Un seul style de bibliographie** pour tout l'article, avec des entrées complètes : auteurs, titre, revue, volume, année, pages, DOI ou numéro arXiv.
- **Nettoyez le source avant de le déposer.** Supprimez les paragraphes en commentaire, les notes privées et les extensions inutiles. arXiv rend le source public.
- **Ne luttez pas contre la classe.** Évitez les espacements à la main, comme `\vspace` et `\\`, pour ajuster la mise en page. Laissez LaTeX composer.

## À vérifier {#checklist}

- [ ] Les sections portent le nom des objets, et chacune s'ouvre sur son but.
- [ ] Theorem est réservé aux résultats principaux.
- [ ] Les résultats connus sont cités avec leur numéro exact, et ne sont pas redémontrés.
- [ ] Les preuves sont en prose, et les principales ont un titre en gras.
- [ ] Seules les équations citées sont numérotées.
- [ ] Les notations sont introduites une fois et ne changent jamais.
- [ ] Le source est propre et compile sur arXiv.
