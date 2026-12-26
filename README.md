# Symplectic Leaves

The personal site of Yassine Ait Mohamed: guides for research, software, writing, a podcast and photographs.

**https://symplectic-leaves.github.io/**

The site is made again by itself, in about two minutes, each time a file changes here.

## Add a photograph

Open the folder of the season and drop the pictures in:
[autumn](https://github.com/symplectic-leaves/symplectic-leaves.github.io/upload/main/photos/autumn) ·
[winter](https://github.com/symplectic-leaves/symplectic-leaves.github.io/upload/main/photos/winter) ·
[spring](https://github.com/symplectic-leaves/symplectic-leaves.github.io/upload/main/photos/spring) ·
[summer](https://github.com/symplectic-leaves/symplectic-leaves.github.io/upload/main/photos/summer)

- The name of the file is the caption: `Mont Bellevue.jpg`, `Mont Bellevue 2.jpg`. Names such as `IMG_1234.jpg` give no caption.
- `.jpg`, `.png`, `.webp` and `.heic` work, up to 25 MB each.
- The site shows copies without the place and the camera. The original file in this repository keeps them, so remove the location before you add a picture taken at a private place.

## Write a text

[Create a file in `posts`](https://github.com/symplectic-leaves/symplectic-leaves.github.io/new/main/posts) named with its date, such as `2027-01-31-my-text.md`, and start from [`posts/_model.md`](posts/_model.md). Formulas are in LaTeX. With `draft: true` at the top, the text stays out of the site, but it can be read in this repository.

## Change or add a guide

Each guide is a file of the folder [`guides`](guides), in Markdown. Its first lines give the title, a one-sentence description and the diagram, an image of `guides/diagrams`. A line that starts with `- [ ]` is an item to tick. [`guides.yml`](guides.yml) gives the order of the guides and their paths: a new guide must appear there.

## The French version

The site is written in English, and the folder [`lang`](lang) holds its French version, published under `/fr/`:

- `lang/fr.yml`: the words of the pages, the titles and the descriptions
- `lang/fr/guides`: the text of each guide, with the same `{#section}` marks as in English
- `lang/fr/posts`: the texts of the page Writing, with the same file names
- `guides/diagrams/fr`: the diagrams

A new guide without a French text appears in English on the French site, with a note. When you change an English guide, change the French file too.

## Add an episode

Put the audio file in [`podcast/audio`](https://github.com/symplectic-leaves/symplectic-leaves.github.io/upload/main/podcast/audio) (up to 25 MB from this page), then create a file in `podcast` from [`podcast/_model.md`](podcast/_model.md). An audio file kept elsewhere works too: write its full address after `audio:`. The feed for podcast applications is `podcast/feed.xml`.

## Change the title, the texts or the software

- [`site.yml`](site.yml): title, introduction, short messages
- [`software.yml`](software.yml): the software page, with the images in `static/tools`

If a file has a mistake, the site stays as it was, and the page [Actions](https://github.com/symplectic-leaves/symplectic-leaves.github.io/actions) says what to correct.

## The animation

`static/leaves.js` draws the symplectic leaves of the bracket {x, y} = εz, {y, z} = x, {z, x} = y on three-dimensional space, and light that follows the Hamiltonian flow of a quadratic energy. For ε = 1 these are Euler's equations of a free rigid body. The colours of the site follow the season. To show the leaves in a text, write `<div class="scene-box"><div class="scene" data-leaves data-side="middle" data-e="1"></div></div>`, where `data-e` is ε.

## Try it on a computer

```
pip install markdown pyyaml pillow pillow-heif
python build.py
python -m http.server -d _site
```

## Licence

The code is under the MIT licence, see `LICENSE`. The texts, episodes and photographs are © Yassine Ait Mohamed. The fonts Inria Serif and Inria Sans are under the SIL Open Font License, see `static/fonts/OFL.txt`.
