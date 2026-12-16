"""Document evidence retrieval is separate from reusable language references.

Ownership is exhaustive. Retrieval adds explicitly linked/nearby context; it
never selects only top-k passages as the document to explain.
"""
from source_graph import structure


def context_bundle(units, assigned, extra=()):
    graph=structure(units);keys=list(units);wanted=set(assigned)|set(extra)
    for key in list(wanted):
        if key not in units:continue
        u=units[key]
        if u.get('parent_id'):wanted.add(u['parent_id'])
        block=graph['blocks'][graph['unit_blocks'][key]]
        anchor=graph['unit_blocks'][key]
        wanted.add(anchor)
        # Same paragraph owns table headers/footnotes; explicit article/form
        # links can span pages. These are context, never automatically covered.
        wanted.update(k for k,v in units.items() if v['source']==u['source'])
        for b in block.get('referenced_blocks',[])+block.get('referenced_forms',[])+block.get('referring_articles',[]):
            wanted.update(graph['blocks'][b]['ids'])
        i=keys.index(key)
        wanted.update(keys[max(0,i-1):i+2])
    return {'source_units':{k:units[k] for k in keys if k in wanted},
            'assigned_units':list(assigned),
            'context_units':[k for k in keys if k in wanted and k not in assigned],
            'document_outline':[{'id':k,'title':b['title'],'kind':b['kind']} for k,b in graph['blocks'].items() if b['title']],
            'unresolved_references':[r for r in graph['unresolved_references'] if r['unit'] in wanted],
            'retrieval_policy':'exhaustive_assignment_plus_explicit_context_not_top_k'}
