# human-age-gender-classification

An age and gender identifier for CCTV cameras in shopping malls, as a desktop application.

The interface is PySide6 (Qt), with a light and a dark theme, and it was rebuilt in December
2026. The detection models are the ones in this folder and are unchanged: the app reads a camera
or a video file, boxes each face it finds, and writes every reading to its own log.

---

### Run

```
pip install -r requirements.txt
python main.py                      # camera
python main.py --video clip.mp4     # or a video file
```

---

### Live video capture

Each face is boxed and labelled with the gender and the age band read from it, with the
confidence behind both. The panel on the right is where the video comes from, how often it
captures, and what it is reading at that moment.

![Live video capture](docs/screenshots/detection.jpg)

The same screen in the dark theme.

![Live video capture, dark theme](docs/screenshots/detection-dark.jpg)

---

### Captured images

Every capture it saved, each labelled with the gender, the age band and the time it was taken.

![Captured images](docs/screenshots/captured-images.jpg)

The set can be sorted, and filtered by age band or by gender.

![Captured images, filtered to one gender](docs/screenshots/captured-filtered.jpg)

---

### Graphs

Captures by age band and by gender, for one date or for all of them, as counts or as shares.

Every capture so far, counted.

![Captures by age band and gender, as bars](docs/screenshots/graphs-bar.jpg)

One date, as a share of that date.

![Captures for one date, as shares](docs/screenshots/graphs-pie.jpg)

---

### Record logs

Every reading it has made, with the date, the time, the gender, the age band and the file the
capture was saved to. The list searches, and exports to CSV.

![Record logs](docs/screenshots/logs.jpg)

![Record logs, searched](docs/screenshots/logs-search.jpg)
