# The demo page

A static page without a build step. Open it through a small server, because browsers block modules
and example files on `file://`:

```bash
python -m http.server -d web 8000
```

| File | Content |
|---|---|
| index.html, style.css | The page |
| app.mjs | Controls and text |
| charts.mjs | Small SVG charts |
| stats.mjs | The statistics, a twin of the Python package |
| table.mjs | Reads pasted or uploaded tables |
| vercel.json | Security headers |
| [examples](examples/README.md) | The example tables |

A visitor's table is never uploaded. The page loads nothing from other sites.
