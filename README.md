# Sample dataset

50 images with polygon annotations from the dataset described in the paper
(2,459 images, 18,224 polygons, six provinces): 40 from the validation subset
and 10 from the training subset.

| Class (id) | Images containing the class | Polygons |
|---|---|---|
| crack (0) | 28 | 97 |
| material loss (1) | 28 | 69 |
| staining (2) | 32 | 335 |
| biological colonization (3) | 20 | 98 |
| **Total** | **50 images** | **599** |

Class definitions follow Table 3 of the paper (aligned with the ICOMOS-ISCS
Illustrated Glossary on Stone Deterioration Patterns).

Label format: YOLO segmentation (`class x1 y1 x2 y2 ...`, normalised coordinates).
The full dataset is available from the corresponding author on reasonable request.

License: CC BY-NC 4.0 (images and annotations).
