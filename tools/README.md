# Εργαλεία

`render.py` μετατρέπει ένα artboard του καμβά (.dc.html) σε PNG για δημοσίευση.

```
python3 tools/render.py <post.dc.html> posts/<ΝΝΝ-λέξη>.png 1080 1350
```

Χρειάζεται τις γραμματοσειρές στον φάκελο `tools/fonts/` (GFS Didot, Literata, Literata Italic, Commissioner από το google/fonts).

`make_reel.py` φτιάχνει Reel 1080×1920 (~10 δευτ., MP4) από το artboard: πρώτα η λέξη, μετά ο ορισμός, το παράδειγμα και στο τέλος όλη η κάρτα.

```
python3 tools/make_reel.py <post.dc.html> reels/<ΝΝΝ-λέξη>.mp4
```
