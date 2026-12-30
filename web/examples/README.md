# Example tables

Sources and licenses: [DATA_LICENSES.md](../../DATA_LICENSES.md).

- her2_gastric.csv: 460 stomach cancers, 15 pathologists, HER2 score 0 to 3. Real.
- til_readers.csv: 564 regions of breast cancer slides, 5 readers, lymphocytes in percent. Real.
- til_experts.csv: 63 regions, 6 experts, the same score. Real.
- cat_lamina_propria.csv, cat_epithelium.csv: 105 regions of cat intestine, 11 pathologists and a published model,
  number of lymphocytes. Real, from animals.
- voices_simulated.csv: 60 voices, 8 listeners and a program, breathiness 0 to 100. Simulated.

Format: one row per case. A column named case, one named slide or patient if cases belong together, one
named algorithm if there is one. Every other column is a reader. Empty cells are missing scores.
