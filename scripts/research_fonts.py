"""Opt-in font check for the controlled macOS typography experiment."""
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape


def missing_faces(output, expected):
    faces = {re.sub(r"^[A-Z]{6}\+", "", line.split()[0])
             for line in output.splitlines()[2:] if line.strip()}
    return sorted(set(expected) - faces)


def export(soffice, pptx, expected=()):
    """Apply supplemental fonts only in this conversion subprocess."""
    with TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        env = os.environ.copy()
        if expected:
            fonts = Path("/System/Library/Fonts/Supplemental")
            if not fonts.is_dir():
                raise RuntimeError("Requires macOS Supplemental fonts")
            conf = folder / "fonts.conf"
            conf.write_text(f'<fontconfig><dir>{fonts}</dir>'
                            f'<cachedir>{escape(str(folder))}</cachedir></fontconfig>')
            env["FONTCONFIG_FILE"] = str(conf)
        pdf = pptx.with_suffix(".pdf")
        rendered = folder / pdf.name
        subprocess.run([str(soffice), "-env:UserInstallation=" + (folder/"profile").as_uri(),
                        "--headless", "--convert-to", "pdf", "--outdir", str(folder), str(pptx)],
                       env=env, check=True, timeout=120)
        output = subprocess.check_output(["pdffonts", str(rendered)], text=True, timeout=30)
        missing = missing_faces(output, expected)
        if missing:
            raise RuntimeError(f"Missing expected PDF font faces: {missing}")
        pdf.write_bytes(rendered.read_bytes())
        pdf.with_suffix(".fonts.txt").write_text(output)
