"""Local, bounded image-page OCR. Confidence is not an accuracy guarantee."""
import json,os,re,subprocess,time
import xml.etree.ElementTree as ET
from difflib import SequenceMatcher
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]


def rendered_size(pdf_path,page,w,h):
    """The words are measured after /Rotate. On some Poppler versions the
    surrounding <page> still reports the unrotated MediaBox. Only correct
    an explicit quarter turn with matching physical dimensions.
    """
    if abs(w-h)<.1 or not pdf_path.exists():return w,h
    try:
        result=subprocess.run(['pdfinfo','-f',str(page),'-l',str(page),'-box',str(pdf_path)],
                              check=True,capture_output=True,timeout=5)
        info=result.stdout.decode(errors='replace')
        pattern=r'^Page\s+'+str(page)+r'\s+'
        rot=re.search(pattern+r'rot:\s+(-?\d+)\s*$',info,re.M)
        media=re.search(pattern+r'MediaBox:\s+([+-]?[\d.]+)[ \t]+([+-]?[\d.]+)[ \t]+([+-]?[\d.]+)[ \t]+([+-]?[\d.]+)\s*$',info,re.M)
        if rot and int(rot[1])%180==90 and media:
            a,b,c,d=map(float,media.groups())
            if abs(c-a-w)<.03 and abs(d-b-h)<.03:return h,w
    except (OSError,ValueError,subprocess.SubprocessError):pass
    return w,h


def native_words(pdf_path, page):
    """Native positions in the normalized coordinate space used by OCR."""
    try:
        result=subprocess.run(['pdftotext','-f',str(page),'-l',str(page),'-bbox',str(pdf_path),'-'],capture_output=True,timeout=10)
        # Non-printing control characters used as spacers in embedded
        # fonts are not valid in the XML transport. The native passages
        # are preserved. Only this temporary geometry stream is filtered.
        root=ET.fromstring(re.sub(rb'[\x00-\x08\x0b\x0c\x0e-\x1f]',b' ',result.stdout))
        p=next(e for e in root.iter() if e.tag.endswith('}page') or e.tag=='page')
        w,h=rendered_size(pdf_path,page,float(p.attrib['width']),float(p.attrib['height']))
        return [{'text':''.join(e.itertext()),'box':[float(e.attrib[k])/scale for k,scale in [('xMin',w),('yMin',h),('xMax',w),('yMax',h)]]}
                for e in p.iter() if e.tag.endswith('}word') or e.tag=='word']
    except (ValueError,KeyError,StopIteration,ET.ParseError,OSError,subprocess.SubprocessError):
        return []


def control_terms(s):
    import unicodedata
    text=re.sub(r'\s+','',unicodedata.normalize('NFKC',s))
    return re.findall(r'제외|제한|미만|면제|불포함|포함|불가|필수|무료|이상|이하|이내|이전|이후|초과|금지|안됨|한정|취소|미납|반드시|아니|않음|없음|[≤≥≦≧]|(?<![-<>])[<>](?=\d)|\d+(?:[.]\d+)?(?:만?원|[세명%]|개월|시간|일이내|일간|까지|회당|건당)',text)

def overlaps_native(line, words):
    """Only match the same printed area. A repeated condition in a screenshot
    elsewhere on the same sheet may have its own owner. Native type rectangles
    can be more than twice as high as the ink detected by the camera.
    """
    from photo_integrity import rect
    import unicodedata
    if not rect(line):return False
    x,y,w,h=line['box']
    normalize=lambda s:re.sub(r'[^가-힣A-Za-z0-9%≤≥≦≧]','',unicodedata.normalize('NFKC',s)).lower()
    recognized=normalize(line['text'])
    if not recognized:return False
    former=[];same=[];positions=[]
    for word in words:
        a,b,c,d=word['box']
        if d<=y or b>=y+h or c<=x or a>=x+w or d<=b or c<=a:continue
        hor=min(x+w,c)-max(x,a);ver=min(y+h,d)-max(y,b)
        if (hor*ver)/((c-a)*(d-b))>=.6:former.append(word)
        if (ver>=.67*min(d-b,h) and hor>=.55*min(w,c-a)
            and abs(y+h/2-(b+d)/2)<.48*max(h,d-b)):
            same.append(word);positions.append((a,c))
    def joined(group):
        return normalize(''.join(v['text']for v in sorted(group,key=lambda v:v['box'][0])))
    if former:
        original=joined(former)
        if len(original)>=len(recognized)*.8 and SequenceMatcher(None,original,recognized).ratio()>=.82:
            # Similarity of the rest cannot license swallowing an extra
            # restriction at the edge of the OCR box.
            if control_terms(line['text'])==control_terms(' '.join(z['text']for z in sorted(former,key=lambda v:v['box'][0]))):return True
    if not same:return False
    # This additional route accepts verbatim characters only. Check both
    # ends; a fine-print appendix may have additional words on either side.
    if min(a for a,_ in positions)>x+.24*w or max(b for _,b in positions)<x+.76*w:return False
    def exact(group):
        raw=' '.join(v['text']for v in sorted(group,key=lambda v:v['box'][0]))
        return recognized in normalize(raw) and control_terms(raw)==control_terms(line['text'])
    def band(v):return sum(v['box'][1::2])/2
    # Oversized native fonts can reach into the following line. Never
    # interleave the two baselines when checking equality.
    groups=[]
    for word in sorted(same,key=band):
        if not groups or band(word)-band(groups[-1][0])>.35*h:groups.append([])
        groups[-1].append(word)
    if len(groups)>1:
        for group in groups:
            if (min(v['box'][0] for v in group)<=x+.24*w and max(v['box'][2] for v in group)>=x+.76*w and
                    exact(group)):return True
        return False
    return exact(same)

def repeated_constraint(text):
    """Do not discard a second occurrence of an express condition outside
    its native location, e.g. a tariff or exception in another picture."""
    s=re.sub(r'\s+','',text)
    if re.fullmatch(r'제\d+회',s):return False
    return bool(re.search(r'\d+(?:[.]\d+)?(?:[~:–∼]\d+|천원|만?원|%|시|분|월|일|명|세|건|회|개월|시간)(?!간표)|(?:신청|제출|접수|등록|이용)(?:불가|가능|마감|금지|필수|완료|취소)|이상|이하|제외|불가능|무료|이내|면제|환불|납부(?:가능|불가|기한|완료|해야|하세요)|제한|미만|넘을|초과|안됨|안돼|반드시|필수',s))

def extra_ink(line,words,native):
    if overlaps_native(line,words):return False
    phrase=re.sub(r'\s+','',line['text'])
    if not phrase:return False
    if phrase not in native:return True
    # Bare repeated menu labels don't supply a new fact. Keep their
    # original positions in the scan. Confident conditions at a separate
    # location can be valid for another owner and deserve their own line.
    from photo_integrity import rect
    if not words or not repeated_constraint(phrase) or not rect(line):return False
    x,y,w,h=line['box']
    for word in words:
        a,b,c,d=word['box']
        if min(x+w,c)-max(x,a)>.2*min(c-a,w) and min(y+h,d)-max(y,b)>.4*min(d-b,h):return False
    return True


def uncovered_ink(pdf_path,page):
    """Detect outlined text left off the selectable layer. A single title,
    vector logo and ruled borders should not turn a clean text PDF into OCR.
    Map native glyphs out of the thumbnail, then count horizontal runs in
    distinct rows of the rest. No thumbnail or recognised data leaves here.
    """
    if not pdf_path.exists():return False
    try:
        ppm=subprocess.run(['pdftoppm','-f',str(page),'-l',str(page),'-singlefile','-gray','-scale-to','544',str(pdf_path)],capture_output=True,timeout=5,check=True)
        sig=ppm.stdout.split(b'\n',1)[0]
        if sig!=b'P5':return False
        _,wh,peak,data=ppm.stdout.split(b'\n',3)
        w,h=map(int,wh.split())
        if peak!=b'255' or not 0<w<=550 or not 0<h<=550 or len(data)!=w*h:return False
        words=native_words(pdf_path,page)
        above=[[] for _ in range(h)]
        for word in words:
            x,y,right,bottom=word['box']
            if bottom-y>.3 or right-x>.98:continue
            a,b=max(0,int(x*w)-2),min(w,int(right*w)+3)
            for j in range(max(0,int(y*h)-2),min(h,int(bottom*h)+3)):above[j].append((a,b))
        scores=[]
        for i in range(h):
            line=bytearray(data[i*w:i*w+w])
            for a,b in above[i]:
                if a<b:line[a:b]=b'\xff'*(b-a)
            scores.append(len(re.findall(b'[\x00-\xbe]{1,10}(?=[\xbf-\xff]|$)',line)))
        hits=[i for i,v in enumerate(scores) if v>=7]
        return bool(len(hits)>=6 and hits[-1]-hits[0]>=h*.06 and sum(scores[i]for i in hits)>=70)
    except (OSError,ValueError,IndexError,OverflowError,TypeError,subprocess.SubprocessError):return False

def fill_pages(pdf_path,page_texts,page_count,directory):
    binary=Path(os.getenv('NOTICE_OCR_BIN',str(ROOT/'.local/bin/notice-ocr')))
    records={};deadline=time.monotonic()+90
    image_list=subprocess.run(['pdfimages','-list',str(pdf_path)],capture_output=True,timeout=15)
    image_pages=set();large_image_pages=set()
    for line in image_list.stdout.decode(errors='replace').splitlines():
        fields=line.split()
        if len(fields)<14 or not fields[0].isdigit() or fields[2]!='image':continue
        page=int(fields[0]);image_pages.add(page)
        try:area=int(fields[3])*int(fields[4])/max(1,float(fields[12]))/max(1,float(fields[13]))
        except ValueError:continue
        if area>=2:large_image_pages.add(page)
    import raster_fields
    strips=raster_fields.strips(image_list.stdout.decode(errors='replace'))
    for index in range(page_count):
        native=page_texts[index]
        # Also read substantial raster content in mixed PDFs. Existing native
        # text is retained; OCR does not overwrite its spelling or numbers.
        letters=len(re.findall(r'[^\W\d_]',native,re.UNICODE))
        fragmented=index+1 in strips and raster_fields.relevant(native)
        mixed=fragmented or letters>=20 and index+1 in large_image_pages
        # Some posters store glyphs as vector paths. A stray logo in their
        # text layer must not block recognition of the visible page.
        logo_only=bool(re.fullmatch(r'(?:CI|BI|LOGO|로고|기관로고)',re.sub(r'\s+','',native),re.I))
        if not mixed and not logo_only and 0<letters<155 and uncovered_ink(pdf_path,index+1):
            mixed=True
        if not mixed and (letters>=20 or (letters and not logo_only and index+1 not in image_pages)):continue
        try:
            if not binary.is_file():raise RuntimeError('사진 글자 인식기를 찾지 못했습니다.')
            remaining=deadline-time.monotonic()
            if remaining<=0:raise RuntimeError('사진 글자 인식 시간 한도에 도달했습니다.')
            prefix=Path(directory)/f'ocr-{index+1}'
            render=subprocess.run(['pdftoppm','-f',str(index+1),'-l',str(index+1),'-scale-to','2200','-singlefile','-png',str(pdf_path),str(prefix)],capture_output=True,timeout=min(30,remaining))
            if render.returncode:raise RuntimeError('사진으로 된 쪽을 열지 못했습니다.')
            remaining=deadline-time.monotonic()
            if remaining<=0:raise RuntimeError('사진 글자 인식 시간 한도에 도달했습니다.')
            result=subprocess.run([str(binary),str(prefix)+'.png'],capture_output=True,timeout=min(45,remaining))
            if result.returncode:raise RuntimeError('사진의 글자를 읽지 못했습니다.')
            data=json.loads(result.stdout);lines=data.get('lines',[])
            if not isinstance(lines,list) or any(not isinstance(line,dict) or not isinstance(line.get('text'),str) for line in lines):raise ValueError('invalid OCR')
        except (RuntimeError,ValueError,OSError,subprocess.SubprocessError):
            records[index+1]={'engine':'local_ocr','lines':[],'unreadable':True,'partial_native_retained':mixed,
                             'error':'이 쪽의 사진 속 글자를 끝까지 읽지 못했습니다. 원본 사진을 확인해 주세요.'}
            continue
        recognized='\n'.join(line['text'] for line in lines)
        if len(re.findall(r'[^\W\d_]',recognized,re.UNICODE))<5:
            records[index+1]={'engine':data.get('engine'),'lines':lines,'unreadable':True,'partial_native_retained':mixed}
            continue
        # Preserve an existing native header if the OCR does not contain it.
        compact=re.sub(r'\s+','',recognized)
        extra=[] if logo_only else [s for s in native.splitlines() if s.strip() and re.sub(r'\s+','',s) not in compact]
        if mixed:
            native_compact=re.sub(r'\s+','',native)
            words=native_words(pdf_path,index+1)
            retained=[l for l in lines if extra_ink(l,words,native_compact)]
            supplement=[l['text'] for l in retained]
            page_texts[index]=native+('\n\n[사진에서 추가로 읽은 글자]\n'+'\n'.join(supplement) if supplement else '')
        else:page_texts[index]=recognized+('\n'+'\n'.join(extra) if extra else '')
        if not mixed:retained=lines
        from photo_integrity import revisit
        from visual_join import wants_second_read,fill_inline
        corroboration=[] if fragmented or mixed and wants_second_read(native,retained) else None
        good,needs_detail,second=revisit(pdf_path,index+1,retained,directory,binary,deadline,corroboration=corroboration)
        moved=[];changes=[]
        if corroboration:
            native,moved,changes=fill_inline(native,words,good,corroboration)
        if fragmented and corroboration:
            native,good,quantity,proof,flagged=raster_fields.join(native,words,lines,corroboration,good)
            changes.extend(proof);moved.extend(quantity);needs_detail.extend(flagged)
            import field_year
            native,good,merged,notes=field_year.attach(native,words,good,corroboration,
                 field_year.reader(pdf_path,index+1,Path(directory),binary,deadline))
            changes.extend(notes);moved.extend(merged)
        if needs_detail or moved:
            supplement='\n'.join(l['text']for l in good if l not in moved)
            if mixed:
                page_texts[index]=native+('\n\n[사진에서 추가로 읽은 글자]\n'+supplement if supplement else '')
            else:page_texts[index]=supplement+('\n'+'\n'.join(extra) if extra else '')
        if moved:
            good=[dict(v,inline_bridge=True) if v in moved else v for v in good]
        records[index+1]={'engine':data['engine'],'lines':good,'small_print_rechecked':second,'confirmed_inline_groups':changes,
                         'photo_review':[dict(box=v['box'],reason=v['reason'])for v in needs_detail],
                         'native_overlap_removed':len(lines)-len(retained) if mixed else 0,
                         'low_confidence_count':sum(l['confidence']<.75 for l in lines),
                         'mixed_native_ocr':mixed,'table_structure_verified':False}
    return records
