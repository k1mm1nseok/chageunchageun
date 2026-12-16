"""Start the local notice reader with python3 work/notice-reader/server.py."""
import json
import document_body
import secrets
import stat
import review_bridge
import role_hints
import pair_lookup
import threading
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from service import MAX_UPLOAD, MODEL, WEB_VERSION, CACHE_SIGNATURE, ReaderError, analyze_pdf, connect_evidence, save_json, prepare_image

PAGE = Path(__file__).resolve().parents[2] / "outputs/notice-reader/index.html"
ARCHIVE = Path(__file__).resolve().parents[2] / ".local" / "notice-responses"
PORT = int(__import__('os').getenv('NOTICE_PORT', '8776'))
TOKEN = secrets.token_hex(32)
ACTIVE = threading.BoundedSemaphore(1)

def attach_saved_review(saved,folder):
    """Only show editorial findings for the exact response that was reviewed."""
    path=folder/'editorial-review.json'
    if not path.exists():return saved
    try:
        review=json.loads(path.read_text())
        if review.get('draft_sha256')!=hashlib.sha256((folder/'draft.json').read_bytes()).hexdigest():return saved
        for finding in review.get('findings',[]):
            if not all(ref in saved['passages'] for ref in finding.get('sources',[])):continue
            saved['issues'].append(dict(code='editorial_omission',message=finding['message'],
                sources=finding['sources'],review_origin='assistant_source_comparison'))
            if finding.get('quarantine') and finding.get('heading'):
                for item in saved['items']:
                    if item['heading']!=finding['heading']:continue
                    for clause in item['clauses']:
                        if not set(clause.get('sources',[]))&set(finding['sources']):continue
                        clause['text']='이 설명의 적용 범위가 원문과 달라요. 아래 원문에서 대상과 조건을 확인해 주세요.'
                        for key in ('reading_structure','details','relation','reading_notes'):
                            clause.pop(key,None)
                        clause['state']='needs_review';clause['kind']='확인 필요'
                        clause['confirmation']={'title':'적용 범위를 확인할 부분','type':'editorial_review',
                                                'action':finding['message']}
        if review.get('findings'):
            saved['state']='needs_review'
            saved['message']='검토 중 빠진 안내를 찾았어요. 추가로 확인할 안내에 원문을 함께 표시했어요.'
    except (OSError,ValueError,KeyError):pass
    return saved


# Earlier prose instructions have identical source IDs. Revalidate these drafts
# and apply the reading view locally without a new model request.
# Identical evidence addresses, prior to the action-integrity pass. Replay locally.
INTEGRITY_BASE_SIGNATURE="a6fd0c248d18cd4b4a7084ef6d2f55d706c6b3637d9554541c8424cc1ac08a2f"
PRE_REWRITE_SIGNATURE="b8a3fa6175c3729b4dde757d5e5b2c0cc24e72adbca7d0013a8db89f3df42af6"
PRE_PROSE_SIGNATURE="a00d3ff18df3f0192cf10527c1c4307a3a789fdb4d7349e87275de856967972a"
# Previous draft format has identical evidence IDs but no purpose vote.
ACTION_PREVIOUS_SIGNATURE="df17add1258f9f61343564382f93da97c98f1baf2694c936ff63c7830209c1c0"
# The digest, model and version are checked separately by the caller.
PRE_FILTER_SIGNATURE="089080e7c9de0eae83cef3a8880852746daf6ec83ef5a795e49c4654b6d2cdc2"

BODY_FILTER_SIGNATURE="f7a1a8b75f37140421ef4b90681d688338d8223386e733f911937c3f980e2dbe"

def revalidate_folder(folder, prior=False):
    def read(name):
        return json.loads((folder/name).read_text())
    draft=read('draft.json')
    passages=read('passages.json')
    info=read('source-filter.json') if (folder/'source-filter.json').exists() else []
    units=read('source-units.json') if (folder/'source-units.json').exists() else {}
    if prior and units and draft.get('presentation')=='general_document':
        protected=set()
        if (folder/'editorial-review.json').exists():
            for note in read('editorial-review.json').get('findings',[]):
                protected.update(note.get('sources',[]))
        draft,body,excluded=document_body.project_cached(draft,passages,units,protected)
        info=info+document_body.source_info(passages,excluded)
        passages=body
    saved=connect_evidence(draft,passages,read('retrieval.json'))
    saved=attach_saved_review(saved,folder)
    saved['source_filter']=info
    if units:
        from evidence_units import coverage
        active={k:v for k,v in units.items() if v['source'] in passages}
        import action_plan
        action_plan.attach(saved,active,draft.get('meaning_plan',{}).get('purpose'))
        if (folder/'guide-audit.json').is_file():
            import reading_map
            reading_map.attach(saved,active,read('guide-audit.json'))
        saved['delivery']['source_units']=coverage(active,saved)['counts']
    if (folder/'input.json').is_file() and (signature:=read('input.json').get('directory_sha256')):
        import directory_grid
        if signature!=hashlib.sha256((folder/'directory.json').read_bytes()).hexdigest():
            raise ValueError('요금표를 다시 확인하지 못했어요.')
        directory_grid.attach(saved,read('directory.json'))
    return saved


def local_entry(info):
    """Do not hydrate cloud placeholders on the upload request thread."""
    # Some Python builds omit the macOS SF_DATALESS name.
    return not (stat.S_ISLNK(info.st_mode)
                or getattr(info, 'st_flags', 0) & getattr(stat, 'SF_DATALESS', 0x40000000)
                or getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_OFFLINE', 0x1000))


def cached_matches(digest):
    """Newest usable local result first. Read each manifest at most once."""
    candidates = []
    for folder in ARCHIVE.glob('notice-*'):
        try:
            if not local_entry(folder.lstat()):
                continue
            meta = (folder / 'input.json').lstat()
            if stat.S_ISREG(meta.st_mode) and local_entry(meta):
                candidates.append((meta.st_mtime_ns, folder))
        except OSError:
            continue
    for _, folder in sorted(candidates, reverse=True):
        try:
            info = json.loads((folder / 'input.json').read_text())
            if not (isinstance(info, dict) and info.get('pdf_sha256') == digest
                    and info.get('model') == MODEL and info.get('pipeline_version') == WEB_VERSION
                    and info.get('cache_signature') in (CACHE_SIGNATURE, INTEGRITY_BASE_SIGNATURE, PRE_REWRITE_SIGNATURE,
                        PRE_PROSE_SIGNATURE, ACTION_PREVIOUS_SIGNATURE, PRE_FILTER_SIGNATURE, BODY_FILTER_SIGNATURE)):
                continue
            # A partial copy must never bypass editorial review or source checks.
            if any(not local_entry(p.lstat()) for p in folder.glob('*.json')):
                continue
            yield folder, info
        except (OSError, ValueError):
            continue


class ReaderHandler(BaseHTTPRequestHandler):
    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def json_reply(self, status, value):
        self.reply(status, json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def allowed_host(self):
        return self.headers.get("Host") in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}

    def do_GET(self):
        route=urlsplit(self.path).path
        if self.allowed_host() and route=='/roles':
            page=Path(__file__).with_name('roles.html').read_text().replace('READER_TOKEN',TOKEN)
            self.reply(200,page.encode(),'text/html; charset=utf-8')
            return
        if self.allowed_host() and route=='/api/retrieval-status':
            self.json_reply(200,{'pipeline':WEB_VERSION,'role_model':role_hints.version(),'review_index':review_bridge.status(),'pair_index':pair_lookup.status()})
            return
        if self.allowed_host() and route in {f'/examples/{name}.{suffix}' for name in ('tax','jeonbuk') for suffix in ('json','pdf')}:
            file=PAGE.parent/route.lstrip('/')
            if not file.is_file():self.reply(404,b'Not found','text/plain');return
            self.reply(200,file.read_bytes(),'application/pdf' if file.suffix=='.pdf' else 'application/json; charset=utf-8');return
        if self.allowed_host() and self.path in {f"/assets/{name}.png" for name in ("calendar", "document", "people", "learning", "card")}:
            self.reply(200, (PAGE.parent / self.path.lstrip("/")).read_bytes(), "image/png")
            return
        if not self.allowed_host() or route not in ("/", "/index.html", "/notice-reader/index.html"):
            self.send_error(404)
            return
        page = PAGE.read_text().replace('name="reader-token" content=""', f'name="reader-token" content="{TOKEN}"')
        self.reply(200, page.encode(), "text/html; charset=utf-8")

    def stream_notice(self,pdf):
        self.send_response(200)
        self.send_header("Content-Type","application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Connection","close")
        self.close_connection=True
        self.end_headers()
        def emit(event):
            self.wfile.write((json.dumps(event,ensure_ascii=False)+'\n').encode('utf-8'))
            self.wfile.flush()
        try:
            result=analyze_pdf(pdf,ARCHIVE,progress=emit)
            emit(dict(type='done',result=result))
        except ReaderError as exc:
            emit(dict(type='error',error=str(exc)))
        except (BrokenPipeError,ConnectionResetError,TimeoutError):
            return
        except Exception:
            emit(dict(type='error',error='문서를 처리하지 못했어요.'))

    def do_POST(self):
        if self.path not in ("/api/notice", "/api/notice/cache", "/api/prepare", "/api/roles"):
            self.send_error(404)
            return
        if (not self.allowed_host() or self.headers.get("Origin") != "http://" + self.headers["Host"]
                or not secrets.compare_digest(self.headers.get("X-Reader-Token", ""), TOKEN)):
            self.send_error(403)
            return
        if self.path=='/api/roles':
            # In-memory diagnostic view only. No uploads, archive or generation.
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=24000 or self.headers.get_content_type()!='text/plain':
                    raise ValueError
                self.connection.settimeout(5)
                text=self.rfile.read(size).decode('utf-8').strip()
                if not text or len(text)>6000:raise ValueError
            except (ValueError,TimeoutError):
                self.json_reply(400,{'error':'원문을 6천 자 이내로 입력해 주세요.'})
                return
            info=role_hints.inspect(text)
            tips=[t for ids,t in role_hints.aids({'u':info},['u'],{'u':1})]
            matches=[dict(label=h['label'],text=h['text']) for h in pair_lookup.lookup(text)]
            self.json_reply(200,dict(**info,tips=tips,examples=matches,enabled=bool(role_hints.load())))
            return
        allowed_types=('image/jpeg','image/png') if self.path=='/api/prepare' else ('application/pdf',)
        if self.headers.get("Content-Type") not in allowed_types:
            self.json_reply(415, {"error": "PDF 파일을 올려 주세요."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = 0
        if not 0 < size <= MAX_UPLOAD:
            self.json_reply(413, {"error": "12MB 이하의 PDF를 선택해 주세요."})
            return
        if not ACTIVE.acquire(blocking=False):
            self.json_reply(409, {"error": "문서 한 건을 처리 중입니다. 완료된 뒤 다시 시도해 주세요."})
            return
        try:
            self.connection.settimeout(30)
            pdf = self.rfile.read(size)
            if len(pdf) != size:
                raise ReaderError("파일을 끝까지 받지 못했습니다.")
            if self.path=='/api/prepare':
                self.reply(200,prepare_image(pdf),'application/pdf')
                return
            if self.path == '/api/notice/cache' or self.headers.get('X-Reader-Cache')=='reuse':
                digest = hashlib.sha256(pdf).hexdigest()
                for folder, saved_input in cached_matches(digest):
                    try:
                        previous=json.loads((folder/'notice.json').read_text())
                        # Revalidate raw saved output; never overwrite provider/draft evidence.
                        saved=revalidate_folder(folder,saved_input['cache_signature'] in {PRE_FILTER_SIGNATURE,BODY_FILTER_SIGNATURE})
                        saved.update(request_id=folder.name,cached=True,
                            generation_pipeline=saved_input.get('pipeline_version'),
                            prompt_regenerated=False,processing_seconds=previous.get('processing_seconds'),
                            stage_seconds=previous.get('stage_seconds'))
                        save_json(folder/'notice.revalidated.json',saved)
                        self.json_reply(200,saved)
                        return
                    except (OSError,ValueError):
                        continue
                if self.path=='/api/notice/cache':
                    self.json_reply(404,{'error':'저장된 설명이 없습니다.'})
                    return
            if 'application/x-ndjson' in self.headers.get('Accept',''):
                self.stream_notice(pdf)
                return
            response = analyze_pdf(pdf, ARCHIVE, progress=lambda event:None)
            self.json_reply(200, response)
        except ReaderError as exc:
            self.json_reply(exc.status, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return
        except Exception:
            self.json_reply(500, {"error": "서버에서 문서를 처리하지 못했습니다."})
        finally:
            ACTIVE.release()


def warm_search():
    # Load only the local encoder and index. No user content or network calls.
    import hybrid_rank
    from verified_examples import signature
    stamp=signature()
    if stamp:hybrid_rank.batch_vectors(stamp,['공문서 용어 설명'])

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), ReaderHandler)
    print(f"http://127.0.0.1:{PORT}/", flush=True)
    threading.Thread(target=warm_search,daemon=True).start()
    server.serve_forever()
