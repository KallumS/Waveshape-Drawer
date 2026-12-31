"""The chat as an OpenDocument text file, as Good Idea keeps its own:
the user's messages and Claude's replies - no tool calls, their output or
system text.

    python3 tools/backup.py ~/.claude/projects/<project>/<session>.jsonl \
        "docs/Waveshape Drawer backup DDMMYY.odt"

A third argument dates the title ("2 December 2026" by default).
Background-task notices, worker restarts and hook messages are left out:
they reach the transcript as user turns but are not the user's words. So
are the session's own notices (a usage limit reached), which reach it as
Claude's turns but are not Claude's."""
import json, re, sys, zipfile
from xml.sax.saxutils import escape

src, out = sys.argv[1], sys.argv[2]
TITLE_DATE = sys.argv[3] if len(sys.argv) > 3 else "2 December 2026"
turns = []
for line in open(src):
    d = json.loads(line)
    t = d.get("type")
    if t == "user" and not d.get("isMeta"):
        m = d["message"]["content"]
        texts = [m] if isinstance(m, str) else [c["text"] for c in m if c.get("type") == "text"]
        for x in texts:
            x = re.sub(r"<system-reminder>.*?</system-reminder>", "", x, flags=re.S)
            # notices from the session, not the user: background tasks
            # finishing, the worker restarting, hooks
            x = re.sub(r"<task-notification>.*?</task-notification>", "", x, flags=re.S)
            x = "\n".join(ln for ln in x.split("\n")
                          if not ln.startswith(("This session's worker process was restarted",
                                                "Stop hook feedback", "[SYSTEM NOTIFICATION"))).strip()
            if x:
                turns.append(("You", x))
    elif t == "assistant" and not d.get("isApiErrorMessage") and d["message"].get("model") != "<synthetic>":
        for c in d["message"].get("content", []):
            if c.get("type") == "text" and c["text"].strip():
                if turns and turns[-1][0] == "Claude":
                    turns[-1] = ("Claude", turns[-1][1] + "\n" + c["text"].strip())
                else:
                    turns.append(("Claude", c["text"].strip()))

paras = []
paras.append(f'<text:h text:style-name="H" text:outline-level="1">Waveshape Drawer - chat backup, {escape(TITLE_DATE)}</text:h>')
for who, text in turns:
    paras.append(f'<text:p text:style-name="Who">{who}</text:p>')
    for ln in text.split("\n"):
        paras.append(f'<text:p text:style-name="Body">{escape(ln)}</text:p>')

content = f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" office:version="1.2">
<office:automatic-styles>
 <style:style style:name="H" style:family="paragraph"><style:text-properties fo:font-size="16pt" fo:font-weight="bold"/></style:style>
 <style:style style:name="Who" style:family="paragraph"><style:paragraph-properties fo:margin-top="0.3cm"/><style:text-properties fo:font-weight="bold"/></style:style>
 <style:style style:name="Body" style:family="paragraph"/>
</office:automatic-styles>
<office:body><office:text>
{chr(10).join(paras)}
</office:text></office:body></office:document-content>'''
manifest = '''<?xml version="1.0" encoding="UTF-8"?>
<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2">
 <manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>
 <manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
</manifest:manifest>'''
with zipfile.ZipFile(out, "w") as z:
    z.writestr(zipfile.ZipInfo("mimetype"), "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
    z.writestr("META-INF/manifest.xml", manifest, compress_type=zipfile.ZIP_DEFLATED)
    z.writestr("content.xml", content, compress_type=zipfile.ZIP_DEFLATED)
print(len(turns), "turns")
