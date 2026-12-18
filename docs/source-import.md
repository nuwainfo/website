# Maintain the original website capture

The [migration architecture](migration.md) defines the source roles. HTTrack saves the original site's HTML and web assets for repeatable comparison. The private repository stores a compressed capture as split files so the normal build can reconstruct the source without accessing the old CMS.

## Standard import workflow

1. Obtain the approved HTTrack capture and retain its original ZIP, capture date, SHA-256 and `hts-cache/new.txt` URL/status mapping as the reference evidence.
2. In the reviewed private repository environment (see [setup](../README.md#first-time-setup)), run:

   ```bash
   python tools/import_httrack.py /absolute/path/to/HTTrack.zip
   python build.py
   python -m tests.AcceptanceSuites
   ```

3. Inspect the staged manifest and source diff; compare the generated pages, resources and original URL mappings to the capture. Update the [coverage audit](content-audit.md).
4. Submit the source changes and verification for review. The build extracts the approved packs; the original ZIP and licensed assets remain private.

The importer expects `HTTrack/Nuwa Homepage/www.nuwainfo.com/...` and writes `.snapshot/html-NNN.part`, `.snapshot/assets-NNN.part` and `.snapshot/manifest.json`. It stages the complete new source before replacement, excludes root dynamic endpoints, capture logs and font binaries, and retains captured external resources according to its selection rules. The production acceptance separately validates localized dynamic captures, source HTTP errors/redirects and licensed resources. See the [coverage audit](content-audit.md) for current gaps.

`tools/seed_markdown.py` imports the corporate About and Services content from the approved capture and resets their original fingerprints. Use it only for an intentional baseline update; ordinary editing follows the [content workflow](content-authoring.md).
