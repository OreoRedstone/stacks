import tempfile
from pathlib import Path
import reader


with tempfile.TemporaryDirectory() as directory:
    reader.REPORTS = Path(directory)
    assert b"No briefings yet" in reader.page("/")
    name = "horizon-2026-12-09-en.md"
    (reader.REPORTS / name).write_text("# News\n<script>alert(1)</script>")
    (reader.REPORTS / "credentials.json").write_text("private")
    assert name.encode() in reader.page("/")
    assert b"credentials" not in reader.page("/")
    assert b"&lt;script&gt;" in reader.page("/" + name)
    for path in ("/../credentials.json", "/%2e%2e/credentials.json", "/config.json", "/missing.md", "/" + name + "/extra"):
        assert reader.page(path) is None, path
print("Reader checks passed")
