# Model files

The trained models are not stored in this repository because of their size
(about 290 MB for the static model and several hundred MB for the
visualization model). They are available from the corresponding author on
request. Place them here, or set their paths in `.env`:

| File | Branch | Format | Input |
|---|---|---|---|
| `static/malware_model.h5` | static (final model of the incremental training, Section 4.3.3) | Keras HDF5 | 97,366 binary manifest features |
| `visual/DL_MODEL.keras` | visualization (final model of the incremental training, Section 4.3.3) | Keras | 128 x 128 x 3 byte image |

Files that are part of the repository:

- `static/feature_names.txt`: column order of the static model input (97,366 names).
- `static/lists/*.csv`: the five manifest vocabularies (permissions, services,
  actions, categories, meta-data) used to build the binary vector.
