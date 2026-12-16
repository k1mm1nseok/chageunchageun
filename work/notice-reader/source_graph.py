"""Printed document anchors, not inferred eligibility or semantic relationships."""
import re,copy

ARTICLE=re.compile(r'(?m)^\s*(제\s*\d+\s*조(?:의\s*\d+)?)[\s【(（]')
CHAPTER=re.compile(r'(?m)^\s*(?:제\s*\d+\s*장|[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+)\s+[^\n]{2,70}')
APPENDIX=re.compile(r'(?m)^[ \t]*(?:[<〈\[]\s*(?:별지|별표|붙임)\s*(?:제\s*)?\d+[^\n>〉\]]*[>〉\]]|별지\s*제?\s*\d+\s*호\s*서식(?=[ \t]*(?:$|:))|(?:별표|붙임)\s*\d+(?=\s|[:.]))')
REFERENCE=re.compile(r'제\s*\d+\s*조(?:의\s*\d+)?')
FORM=re.compile(r'별지\s*제?\s*(\d+)\s*호\s*서식')
FORM_ANCHOR=re.compile(r'^\s*[<〈\[]\s*별지\s*제?\s*(\d+)\s*호\s*서식\s*[>〉\]]')

def structure(units):
    """Keep IDs/text unchanged; record nearby printed context and explicit links.

    A link never means an exception applies, and is not an omission exemption.
    Multiple same-number anchors stay ambiguous instead of selecting one.
    """
    blocks={};unit_blocks={};anchors={};current=None
    for key,unit in units.items():
        text=unit['text'];article=ARTICLE.search(text);chapter=CHAPTER.search(text);appendix=APPENDIX.search(text)
        if appendix and re.match(r'^\s*[<〈\[].{0,40}\s*개정',text):appendix=None
        if article or chapter or appendix or current is None:
            current=key
            title=(article or chapter or appendix).group(0).strip() if article or chapter or appendix else ''
            blocks[current]={'title':title,'ids':[],'kind':'article' if article else 'appendix' if appendix else 'chapter' if chapter else 'intro'}
        blocks[current]['ids'].append(key);unit_blocks[key]=current
        if article:
            anchors.setdefault(re.sub(r'\s+','',article[1]),[]).append(current)
    unresolved=[]
    for key,unit in units.items():
        links=[]
        for match in REFERENCE.finditer(unit['text']):
            ref=match.group(0)
            prefix=unit['text'][max(0,match.start()-50):match.start()]
            # "조례 제23조" is not this PDF's identically numbered article.
            # Named external instruments need their own source/version.
            if re.search(r'(?:법|법률|조례|시행령|시행규칙)[\s」』"”)]*$',prefix):
                unresolved.append({'unit':key,'reference':ref,'reason':'external_instrument','preceding_text':prefix.strip()})
                continue
            matches=anchors.get(re.sub(r'\s+','',ref),[])
            if len(matches)!=1:
                unresolved.append({'unit':key,'reference':ref,'reason':'ambiguous_anchor' if matches else 'missing_anchor'})
            for block in matches:
                if block!=unit_blocks[key] and block not in links:links.append(block)
        if links:blocks[unit_blocks[key]].setdefault('referenced_blocks',[]).extend(links)
    for block in blocks.values():
        block['referenced_blocks']=list(dict.fromkeys(block.get('referenced_blocks',[])))
    forms={}
    for key in blocks:
        match=FORM_ANCHOR.match(units[key]['text'])
        if match:forms.setdefault(match[1],[]).append(key)
    for key,unit in units.items():
        owner=unit_blocks[key]
        if blocks[owner]['kind']!='article':continue
        for number in FORM.findall(unit['text']):
            matches=forms.get(number,[])
            if len(matches)!=1:continue
            form=matches[0]
            blocks[owner].setdefault('referenced_forms',[])
            if form not in blocks[owner]['referenced_forms']:blocks[owner]['referenced_forms'].append(form)
            blocks[form].setdefault('referring_articles',[])
            if owner not in blocks[form]['referring_articles']:blocks[form]['referring_articles'].append(owner)
    return {'blocks':blocks,'unit_blocks':unit_blocks,'meaning_inferred':False,'unresolved_references':unresolved}

def attach_printed_context(rows,units):
    """Attach an explicit article's opening as context, never as explained facts.

    Table structure and ambiguous cross-references require the writer's own
    selection. A new article, chapter or numbered appendix ends the old scope.
    """
    graph=structure(units);output=copy.deepcopy(rows)
    for row in output:
        for key in row['ids']:
            unit=units[key]
            if unit.get('kind') in ('table_row','layout_cell'):continue
            anchor=graph['unit_blocks'][key]
            if graph['blocks'][anchor]['kind']=='article' and anchor not in row['ids']+row['context']:
                row['context'].append(anchor)
            block=graph['blocks'][anchor]
            # A printed form reference makes both sides available as context.
            # It does not mark the referenced requirements as explained.
            for linked in block.get('referenced_forms',[])+block.get('referring_articles',[]):
                for ref in graph['blocks'][linked]['ids']:
                    if ref not in row['ids']+row['context']:row['context'].append(ref)
    return output
