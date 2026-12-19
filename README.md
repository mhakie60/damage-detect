# Damage Detect: a Blender add-on for YOLO-assisted damage detection and reporting on historic stone masonry

Code, trained weights and a sample of the annotated dataset accompanying the paper
*"A Photogrammetry-Based Blender Add-on for YOLO-Assisted Damage Detection and
Reporting on Historic Stone Masonry Walls"* (under review).

## Contents

| Folder | Content |
|---|---|
| `addon/` | Blender add-on (`damage_detect_addon.py`, v1.1.1) |
| `weights/` | How to obtain the trained YOLO26-X weights (`best.pt`, Releases page) |
| `sample_dataset/` | 50 annotated images (YOLO segmentation format) |

## What the add-on does

1. **Orthophoto module** – renders orthographic views and normal maps of each
   façade from a textured photogrammetric mesh.
2. **YOLO module** – runs YOLO26 instance segmentation on the orthophotos at native
   resolution and stores each detection as a polygon (JSON).
3. **Report module** – the expert deletes, edits or adds polygons; the add-on then
   produces an HTML/PDF report with per-class area ratios and the origin
   (model / edited / manual) of every mapped region.

The model uses RGB orthophotos only; normal maps are a visual aid for the expert.

## Requirements

- Blender 4.3 (tested), Python 3.11 (bundled with Blender)
- Packages in `requirements.txt`, installed into Blender's Python, e.g.

```bash
"<Blender>/4.3/python/bin/python.exe" -m pip install -r requirements.txt
```

## Installation

1. Blender → *Edit → Preferences → Add-ons → Install from Disk* → select
   `addon/damage_detect_addon.py` and enable it.
2. Open the *Damage Detect* tab in the 3D Viewport side panel (N).
3. Select the weights file (`best.pt`) in the YOLO module.

The interface language (TR/EN) can be switched in the hub panel.

## License

Code: MIT. Weights, images and annotations: CC BY-NC 4.0.
