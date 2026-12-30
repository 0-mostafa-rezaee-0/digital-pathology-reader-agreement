# Tests

```bash
pytest
```

`test_web.py` needs Node 18 or newer. The visit test in `test_page.py` also needs jsdom and is skipped
without it:

```bash
npm install --no-save jsdom        # in the repository root
pytest tests/test_page.py
```

| File | Checks |
|---|---|
| test_published.py | Printed examples from papers |
| test_packages.py | The same numbers as statsmodels and pingouin |
| test_one_more_reader.py | The index by hand, and whether the intervals keep their promise |
| test_marks.py | Matching marks, and the results for the real model |
| test_planner.py | Simulates the planned studies |
| test_table.py | Reading tables, error messages, command line |
| test_web.py | Browser code equals Python code |
| test_page.py | A visit to the page in a simulated browser |
| test_docs.py | Numbers in the documents equal the results |
