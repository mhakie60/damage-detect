# Trained weights

`best.pt` — YOLO26-X instance segmentation (Ultralytics 8.4.235), 4 classes,
trained at imgsz 1024 for 80 epochs (best epoch 77). ~142 MB.

Download: see the **Releases** page of this repository (asset `best.pt`).

Class ids in the weights: 0 `crack`, 1 `erosion` (= material loss),
2 `leke` (= staining), 3 `plant` (= biological colonization).

```python
from ultralytics import YOLO
model = YOLO("best.pt")
results = model.predict("orthophoto.png", imgsz=1024, retina_masks=True)
```
