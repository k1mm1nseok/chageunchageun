"""Build a standalone offline reader from edited guidance and saved source blocks."""
import base64
import gzip
import json
import shutil
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

template = (HERE / "reader.html").read_text()
art = base64.b64encode((HERE / "reading.webp").read_bytes()).decode("ascii")
styles = (HERE / "reader.css").read_text().replace("{{art}}", art)
page = template.replace("{{styles}}", styles)
output = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT / "outputs/notice-reader/index.html"
output.parent.mkdir(parents=True, exist_ok=True)

shutil.copytree(HERE / "assets", output.parent / "assets", dirs_exist_ok=True)

# Bundle the approved artwork and a manually written reading example. Keep
# the actual PDF for page links, including in the downloadable edition.
artwork={'book':"data:image/png;base64,"+base64.b64encode((HERE/'guide-art/book.png').read_bytes()).decode('ascii')}
sample=json.loads((HERE/'guide-example.json').read_text())
pdf=ROOT/'outputs/held34/pdf/D10.pdf'
sample['pdf']=base64.b64encode(pdf.read_bytes()).decode('ascii')
# Keep the full page's article boundaries, including neighbouring repeated lines.
archived=json.loads((ROOT/'outputs/quality35/final/D10/notice.json').read_text())
sample['passages']={k:{field:v[field] for field in ('page','text','article','column','page_geometry','layout_evidence') if field in v}
                    for k,v in archived['passages'].items() if v['page']==sample['page']}
script="const guideSample="+json.dumps(sample,ensure_ascii=False)+";\n"
vendor=HERE/'vendor/pdfjs-5.6.205'
modules={name:base64.b64encode(gzip.compress((vendor/f).read_bytes(),mtime=0)).decode('ascii') for name,f in [('main','pdf.min.mjs'),('worker','pdf.worker.min.mjs')]}
modules['cmaps']={f.name:base64.b64encode(f.read_bytes()).decode('ascii') for f in sorted((vendor/'cmaps').glob('*.bcmap'))}
script+='/* Adobe CMaps.\n'+(vendor/'cmaps/LICENSE').read_text()+'*/\n'
script+='/* PDF.js v5.6.205. Mozilla Foundation.\n'+(vendor/'LICENSE').read_text()+'*/\nconst pdfModules='+json.dumps(modules)+';\n'
script+='\n'.join((HERE / f).read_text() for f in ("reading-priority.js","reading-context.js","reading-topics.js","reading-focus.js","reading-plan.js","reading-body.js","action-brief.js","reading-map.js","directory-grid.js","overview.js","source-position.js","typed-fields.js","reading-desk.js","guide.js","navigation.js","reading-words.js","reading-prose.js","upload.js"))
# Keep the reading font and its license available on localhost and in offline exports.
font_dir = HERE / "vendor/suit-2.0.3"
font_data = base64.b64encode((font_dir / "SUIT-Variable.woff2").read_bytes()).decode("ascii")
screen_css = (HERE / "reading-screen.css").read_text().replace("{{suit_font}}", font_data)
guide_css = (HERE / "guide.css").read_text() + "\n/* " + (font_dir / "LICENSE").read_text() + " */\n" + screen_css
guide_css += "\n" + (HERE / "reading-desk.css").read_text().replace("{{reader_mark}}", base64.b64encode((HERE/"guide-art/reader-mark.svg").read_bytes()).decode("ascii"))
page = page.replace("</style>", guide_css + "</style>").replace("{{book}}", artwork["book"])
output.write_text(page.replace("{{upload_script}}",script))
