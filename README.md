# 3d-erdmodell-fur-netlify

Die ganze Erde als begehbares 3D-Modell im Browser: Häuser, Bäume, Straßen, Spielplätze, Verkehr, Wolken, Tag und Nacht nach echter Uhrzeit. Jeder Ort wird beim Hinfliegen aus offenen Kartendaten aufgebaut.

![Läden in Paris](docs/laeden-paris.png)

## Bauen

```sh
npm ci
npm run build   # Ergebnis in dist/
```

Den Ordner `dist` auf app.netlify.com/drop ziehen. Wer das Repository direkt mit Netlify verbindet, stellt `npm run build` als Build-Befehl und `dist` als Veröffentlichungsordner ein.

## Aufbau

| Ordner | Inhalt |
|---|---|
| `src/` | Quellcode: `main.js` (Oberfläche, Kamera, Verkehr), `worker.js` (Kacheln im Hintergrund), `world.js`, `houses.js`, `scatter.js`, `ground.js`, `clouds.js`, `water.js` |
| `public/` | Seite, Netlify-Weiterleitungen, fertige Modelle und Texturen samt `CREDITS-*.txt` |
| `assets-src/` | Skripte, mit denen die Modelle erzeugt wurden. Rohdownloads fehlen, einige Pfade darin stammen aus der alten Arbeitsumgebung |
| `test/` | Testserver und Hilfsskripte (`node test/serve.mjs`, dann http://localhost:8123) |
| `docs/` | Bilder aus der Seite |

## Was echt ist und was nicht

- Umrisse der Häuser, Straßen und kartierte Bäume sind echt, weitere Bäume kommen aus einer Höhenkarte. Höhe und Dachform der Häuser sind echt, wo sie bekannt sind.
- Fassaden passen zu Land und Baustil, zeigen aber nicht das genaue Haus. Ladennamen sind erfunden.
- Spielgeräte und parkende Autos sind glaubwürdig aufgestellt, nicht kartiert.

## Noch offen

- Tempo auf echten Handys und Grafikkarten ist nicht gemessen.
- Ob Netlify bei `/api/chm/*` Teilabrufe (Range) durchreicht, ist nicht geprüft. Falls nicht, erscheinen nur kartierte Bäume und Wälder.

## Daten

Overture Maps, OpenStreetMap (ODbL), Meta und WRI (Baumhöhen), Mapzen/USGS/Copernicus (Gelände), Esri (Luftbild), EUMETSAT (Wolken), Poly Haven und MakeHuman (CC0). Details in `public/assets/CREDITS-*.txt`.
