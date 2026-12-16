"""Group failed source ownership without joining independent errors together."""

STRUCTURAL = {'invalid_meaning_rule','source_accounting','source_unaccounted',
              'plan_anchor_missing','duplicate_unexplained','source_semantic_omission',
              'repair_source_omission','extraction_failed'}


def replacement_components(old_ownership,new_ownership,targets):
    """An accepted component may not cut either an old or a new rule in half."""
    remaining=set(targets);result=[]
    while remaining:
        component={next(k for k in targets if k in remaining)}
        while True:
            before=set(component)
            for owned in [*old_ownership.values(),*new_ownership.values()]:
                if set(owned)&component:component.update(owned)
            if component==before:break
        remaining-=component;result.append(component)
    return result


def groups(plan, reviews, issues, units, target_chars=2400):
    targets={k for f in plan['issues'] if f['code'] in STRUCTURAL
             for k in f.get('unit_ids',[]) if k in units}
    ownership={r['id']:set(plan.get('ownership',{}).get(r['id'],[])) for r in plan['rules']}
    for rule in plan['rules']:
        rid=rule['id']
        if (issues.get(rid) or reviews.get(rid,{}).get('verdict')!='supported'
                or rule['uncertainty'] or any(n['op']=='unknown' for n in rule['nodes'])):
            targets.update(ownership[rid])
    # Connected components preserve full multi-unit rules, including rules that
    # share an owned unit. Context citations alone never join ownership groups.
    components=[]
    while targets:
        component={next(k for k in units if k in targets)};old=set()
        while True:
            before=set(component)
            for rid,owned in ownership.items():
                if owned & component:component.update(owned);old.add(rid)
            if before==component:break
        targets-=component
        components.append({'units':[k for k in units if k in component], 'rules':sorted(old)})
    batches=[]
    for component in components:
        size=sum(len(units[k]['text']) for k in component['units'])
        if batches and batches[-1]['chars']+size<=target_chars:
            batches[-1]['units']+=component['units'];batches[-1]['rules']+=component['rules'];batches[-1]['chars']+=size
        else:batches.append({**component,'chars':size})
    return batches
