# Step 14: Field Photo Study Plan

**Goal:** find out how well LeafScan works on real photos from local farms, and make it work better.
This is the project's main research contribution: most student projects only report lab accuracy.

---

## 1. Why this matters: what we already know

The model scores **94.2%** on PlantVillage test photos. Those are lab photos: one leaf, plain grey
background, even light. We tested the same model on **PlantDoc**, a public set of real-field photos
of the same diseases (968 photos, 11 of our 13 classes, never used in training):

| Test set | Photos | Accuracy | Top-3 accuracy | Macro F1 |
|---|---|---|---|---|
| PlantVillage test (lab) | 1,071 | **94.2%** | – | 0.944 |
| PlantDoc (field) | 968 | **20.0%** | 50.4% | 0.135 |

**The model mostly fails on real photos.** Worse, the "not sure" check only held back 18% of them,
and when the app did answer it was right only 21% of the time. Results like this are a known
problem with PlantVillage-trained models, and they are why field data matters.

We then added PlantDoc's training photos (~870) to training and tested on PlantDoc's separate test photos (85):

| Model | Field accuracy | Top-3 | App answers | Right when it answers | Lab accuracy |
|---|---|---|---|---|---|
| Lab photos only | 22.4% | 50.6% | 83.5% | 22.5% | 94.2% |
| + ~870 field photos | **35.3%** | **67.1%** | 45.9% | **53.8%** | 91.6% |

Field photos in training clearly help: field accuracy rises, the app holds back unclear photos more
often, and answers it does give are right more than twice as often. Lab accuracy drops a little.
The test set is small (85 photos), so treat these as early numbers.
*(Files: `models/mobilenetv3/field_plantdoc/`, `models/mobilenetv3_field/field_plantdoc_test/`.)*

PlantDoc is licensed CC BY 4.0, so cite it in the report: Singh D., Jain N., Jain P., Kayal P.,
Kumawat S., Batra N. *PlantDoc: A Dataset for Visual Plant Disease Detection.* CoDS-COMAD 2020.
Download (tomato and potato only):
`git clone --depth 1 --filter=blob:none --sparse https://github.com/pratikkayal/PlantDoc-Dataset.git data/plantdoc`
then `git -C data/plantdoc sparse-checkout set --no-cone '/test/Tomato*' '/test/Potato*' '/train/Tomato*' '/train/Potato*'`.

## 2. Research questions

1. **RQ1:** How accurate is the lab-trained model on photos from our local farms?
2. **RQ2:** How much does adding our own field photos to training improve field accuracy, and how many photos are needed?
3. **RQ3:** Does the "not sure" check correctly hold back the photos the model gets wrong?
4. **RQ4:** Which conditions (light, background, several leaves, phone) cause the most errors?
5. **RQ5 (optional):** Does the Grad-CAM heatmap point at the diseased spots on field photos too?

## 3. What to collect

| Item | Target | Minimum |
|---|---|---|
| Photos in total | 600 | 300 |
| Per class (for the classes found locally) | 40–60 | 20 |
| Healthy leaves (tomato and potato) | 60 each | 30 each |
| Farms / sites | 4–6 | 2 |
| Different plants per class | 10+ | 5 |

- Tomato and potato are both grown around Kolkata; **potato season (Dec–Feb)** is now, so late and early
  blight should be findable. Not every disease will be present: record what you find, and skip
  missing classes rather than forcing labels.
- Also collect **30–50 "hard" photos**: several leaves, soil or hands in the frame, shade, a little blur.
  These test RQ4.
- And **30 non-leaf or other-crop photos** (brinjal, chilli, soil, hands, sky) to test the "not sure" check.

## 4. How to take the photos

For each plant, take **3 photos**:
1. One leaf, close up, filling most of the frame (how the app asks users to shoot).
2. The same leaf from about 50 cm, with background visible.
3. The underside of the leaf (late blight and leaf mould show there).

Rules:
- Use the phones farmers actually have (at least 2 different phones in the team). No zoom, no filters.
- Shoot in normal daylight, both sun and shade. Don't use flash.
- Don't pick off or clean the leaves.
- Use the phone's normal camera, not the LeafScan app, so the photos aren't processed first.

## 5. Labels: the most important part

A wrong label makes the whole study wrong. For each photo:
- **Who decides the label:** a plant pathology or agriculture expert, i.e. the local **KVK**, a block
  agriculture officer, or a faculty member from an agricultural university. Ask the mentor
  for a contact. **The team must not label from the app's own answer.**
- Record it in `field_photos/labels.csv` (template: `labels_template.csv`), including who verified it.
- If the expert isn't sure, or it's a disease outside our 13 classes, put the photo in `_unsure/`.
  Don't use those photos for accuracy figures.
- Ask the farmer what the crop history is (sprays used, when symptoms started). Write it in the notes.

## 6. Consent and privacy

- Ask the farmer's permission before photographing their field, and explain that the photos are for
  a college project.
- Keep faces, people and house numbers out of the photos. Don't record the farmer's name or phone
  number in the dataset; use a site code (S01, S02…).
- Keep the photos in the team's shared drive, not in git or public places, unless every farmer agreed.
- If a farmer asks, tell them what the expert found. Don't give spray advice yourselves.

## 7. Avoid fooling ourselves: how to split the data

Photos of the **same plant** look alike. If one goes into training and another into testing, the
score is too high. So:
- Split by **site**: e.g. sites S01–S04 for training and S05–S06 only for testing.
- Freeze the test set before any training and never change it after seeing results.
- Report results on the field test set and the PlantVillage test set side by side.

## 8. Experiments

Run these in order (commands from the project folder):

| # | Experiment | Command | Answers |
|---|---|---|---|
| E1 | Lab model on our field test photos | `python ml/eval_field.py field_photos_test --name ours` | RQ1, RQ3, RQ4 |
| E2 | Lab model on PlantDoc (done: 20.0%) | `python ml/eval_field.py data/plantdoc/test data/plantdoc/train --plantdoc --name plantdoc` | baseline |
| E3 | Train with PlantDoc field photos, test on ours | `python ml/train.py --out mv3_plantdoc --field-train data/plantdoc/train` then E1 with `--arch mv3_plantdoc` | RQ2 |
| E4 | Train with PlantDoc + our training photos | `python ml/train.py --out mv3_ours --field-train data/plantdoc/train field_photos_train` then E1 with `--arch mv3_ours` | RQ2 |
| E5 | How many photos? Repeat E4 with 25%, 50%, 100% of our training photos | same, with smaller folders | RQ2 |
| E6 | Fine-tune the whole network on Google Colab (GPU) with E4's data | to add | RQ2 |
| E7 | Error review: look at the wrong answers in `predictions.csv` and tag each one (light, background, several leaves, blur, label doubt) | by hand | RQ4 |

`eval_field.py` writes accuracy, top-3, macro F1, how often the app answers, accuracy when it
answers, a per-class report, a confusion matrix and a CSV of every prediction.

**Note on E6:** the current models keep the pretrained network frozen and only train the last layer,
which is fast on a CPU but limits how much the model can adapt. Fine-tuning the last few blocks on a
GPU usually helps most on field photos. This needs a small change to `train.py`.

## 9. What goes in the report

- Table: lab vs field accuracy for each model (E1–E5), like the tables in section 1.
- Chart: field accuracy vs number of field training photos (E5).
- Confusion matrices for lab and field.
- Table of error causes from E7, with 4–6 example photos and their heatmaps.
- "Not sure" analysis: how many wrong answers it caught, how many right answers it blocked.
- Limitations: small test set, a few sites only, one season, label uncertainty.

## 10. Steps (build-now order)

1. Ask the mentor for an expert contact (KVK / agri officer / faculty) and approval to visit farms.
2. Pick 4–6 sites and plan visits with the expert where possible.
3. Collect photos (sections 3–4), and record labels and consent (sections 5–6).
4. Sort photos into `field_photos_train/` and `field_photos_test/` **by site** (section 7).
5. Run E1, then E3–E5. Add E6 when a GPU is available.
6. Do the error review (E7).
7. Decide whether the app should switch to the field-trained model (add a decision to `decision.md`),
   then export it for offline use: `python ml/export_web.py --arch <model>`.
8. Write the results into the report (section 9).

## 11. Risks

| Risk | What we do |
|---|---|
| Some diseases not found locally this season | Report only classes found; use PlantDoc for the rest |
| No expert available to verify labels | Use only photos where the disease is clear and two team members agree; say so in the report |
| Too few photos for a reliable test | Combine with the PlantDoc test set; report confidence intervals |
| Farmers worried about photos | Explain the purpose, don't photograph people, share results with them |
| PlantDoc labels have some errors | Known issue; treat PlantDoc numbers as a rough guide, ours as the main result |
