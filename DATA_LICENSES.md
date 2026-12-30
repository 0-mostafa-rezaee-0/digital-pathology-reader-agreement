# Data in this folder

Files are in web/examples unless a folder is named.

| File | From | License | What was changed |
|---|---|---|---|
| her2_gastric.csv | Zhu X. and others, *HER2 IHC scores from 15 pathologists for 460 gastric cancer cases*, https://doi.org/10.5281/zenodo.18357643, file HER2_scores_data.xlsx (md5 437e3aa1162f5b20e3c77ce7c97d4c1f) | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ | Age and sex removed. Scores unchanged. |
| til_readers.csv | US Food and Drug Administration, https://github.com/DIDSR/HTT, commit 78252d93c9f77dcd2fc866068bfb69a0df47b749, inst/extdata/pilotHTT_RST.csv | CC0 1.0 | The five readers who scored most regions on one platform. Regions with fewer than two scores dropped. Regions numbered. |
| til_experts.csv | The same file | CC0 1.0 | Six of the seven expert columns. The seventh scored only a few regions. |
| cat_epithelium.csv, cat_lamina_propria.csv, and data/cat_marks.csv, data/cat_grades.csv | Wulcan J., Keller S., *Artificial intelligence-based quantification of lymphocytes in feline small intestinal biopsies*, BioImage Archive S-BIAD1129, https://doi.org/10.6019/S-BIAD1129. Files under AI_FeBx/test_analysis: input/pathologist_annotations/layerData.json (md5 3940cad076f2b66cacbfdeb516afb0dc), output/lymphocyteValidation/all/predictionsAll.rds (md5 541bc65f831699edd2da664244d03d74), output/wsiAI_vs_path/WSI_validationData.rds (md5 abbaacaf62c27fdf0b791751051f69e6) | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ | Animals, not people. Marks counted per region. Positions moved to the center of each region. Trial marks of two authors and five double clicks removed, as in the authors' own tables. |
| voices_simulated.csv | Made by scripts/prepare_data.py | none needed | Invented. No real voice or person. |

The data hold no names, dates or record numbers. The slide codes of the cat study, such as
"bsl6", are the authors' own public codes. Reader names such as "pathologist3254" are the
codes of the original files. "unknown" means that the profession was not recorded. The FDA and the authors do not endorse this project.

The code has no license of its own yet. That is for the owner of the repository to decide.
