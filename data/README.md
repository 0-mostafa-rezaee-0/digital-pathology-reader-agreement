# Data of the cat study

Source and license: [DATA_LICENSES.md](../DATA_LICENSES.md). The slides are from cats, not people.

- cat_marks.csv: 22,041 marks on lymphocytes. `rater` is p01 to p11 or algorithm. `place` is the tissue in which the
  rater put the cell. `x_um` and `y_um` are micrometers from the center of the region, which is 80 wide. Five marks lie
  more than a few micrometers outside; they are kept, as in the authors' tables.
- cat_grades.csv: the grade of each whole slide, 0 normal to 3 marked, by 11 pathologists. `cells_per_1000um2` is the
  model's density, the median over the pieces of tissue on the slide. The grades for the lamina propria count
  lymphocytes and plasma cells together. The model counts lymphocytes only.

The counts per region are in [web/examples](../web/examples/README.md). Made by scripts/prepare_cat_data.py.
