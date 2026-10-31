# Rebuild snapshot source from HTTrack

The current snapshot is stored in private Git as compressed chunks because the source contains paid HTML template assets and many image files. Do not distribute its chunks publicly.

Run the importer when a new HTTrack capture is available:

```bash
python tools/import_httrack.py /absolute/path/to/HTTrack.zip
python build.py
```

The importer expects the archive structure `HTTrack/Nuwa Homepage/www.nuwainfo.com/...`, and repacks the captured documents into `.snapshot/html-NNN.part` and `.snapshot/assets-NNN.part`. It excludes `/shop/`, `/captcha/`, `/cdn-cgi/`, HTTrack logs, and font binaries. It creates a checked manifest. Root redirects, original CSS/JS, HTML title and copy are retained.

`build_snapshot.py` copies the captured files into `site/` and overlays the private static asset bundle. No Django runtime or database is involved.

Do not delete existing content modules from this repo just to achieve parity; the previous Markdown prototype is intentionally retained, but disabled by default.
