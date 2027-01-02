# Le film de démonstration

Une minute de visite guidée de la carte, construite avec
[HyperFrames](https://github.com/heygen-com/hyperframes) : des compositions HTML
que le moteur rejoue image par image, en déplaçant une timeline GSAP en pause.
Le rendu est donc reproductible — deux passages donnent le même fichier.

**Rien n'est redessiné.** Chaque plan est le site lui-même, filmé dans un
navigateur. Les cartons et les légendes sont la seule chose ajoutée par-dessus.

## Comment les plans sont filmés

Le site n'anime rien dans le temps : une molette ou un glisser déplace la caméra
d'un coup et le dessin suit au `requestAnimationFrame` d'après. `capture/shoot.js`
s'en sert : un petit événement par image, l'attente du dessin, une capture. Le
mouvement obtenu est parfaitement régulier, et indépendant de la vitesse de la
machine — ce qu'un vrai curseur ne donnerait jamais. Les captures sont prises en
3840 × 2160 puis réduites à 1920 × 1080, ce qui lisse le texte de l'interface.

## Refaire le film

```bash
cd site && python3 -m http.server 8777 &      # servir la carte
cd ../video
node capture/shoot.js                          # ~8 min, écrit capture/frames/
bash capture/encode.sh                         # assemble les rushes dans assets/
npx hyperframes@0.10.87 check                  # lint + mise en page + contraste
npx hyperframes@0.10.87 render --fps 30 --quality delivery \
    --video-frame-format png -o franceciv-demo.mp4
```

`capture/frames/` et `assets/` ne sont pas versionnés : ce sont des intermédiaires
(environ 1,5 Go de captures, 150 Mo de rushes) que les deux scripts refabriquent.

## Le découpage

| t | plan | ce qu'on voit |
|---|---|---|
| 0,0 | ouverture | la France entière, carton-titre |
| 5,0 | plateau | plongée jusqu'aux hexagones et aux pictogrammes de terrain |
| 9,0 | relief | travelling des Alpes vers Chamonix |
| 12,6 | lentilles | six lentilles nationales enchaînées en fondu |
| 24,6 | fiches | la fiche de Chamonix, puis celle du Jura |
| 34,6 | économie | la carte des spécialisations, puis l'almanach qui défile |
| 44,6 | outre-mer | les cinq encarts d'outre-mer |
| 47,9 | final | les sources et l'adresse |

Durée 57,5 s, 1920 × 1080, 30 images par seconde, muet.
`SPEC.md` donne les contraintes chiffrées ; `compositions/` contient une scène
par plan, éditable à la main ou dans l'application HyperFrames.
