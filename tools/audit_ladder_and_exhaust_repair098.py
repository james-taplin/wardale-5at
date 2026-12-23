"""Extend the strict nine-loop audit with exactly two ladder-folder reparents.

All original protection checks still run. The only additional normalization is
the declared car-root -> native walkable move, including derived sibling indices.
Trigger poses, sizes, flags, routes and all other data remain protected.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / 'tools/audit_exhaust_repair098.py').read_text()
cut = source.index('before, after = StrictBundle(')
exec(compile(source[:cut], 'strict_exhaust_definitions', 'exec'))

original_path = StrictBundle.pathgo
original_raw = raw_stable

def canonical_ladder_path(self, go):
    path = original_path(self, go)
    return re.sub(r'/\[colliders\]@[a-f0-9]{12}/\[walkable\]@[a-f0-9]{12}(?=/\[5AT ladders\]@)', '', path)

StrictBundle.pathgo = canonical_ladder_path

def raw_stable(bundle, obj, include_audio_payload=True):
    data = original_raw(bundle, obj, include_audio_payload)
    if obj.type.name != 'Transform':
        return data
    go = bundle.goid(obj.path_id)
    name = bundle.tree(go)['m_Name']
    father = data['m_Father']['m_PathID']
    parent_go = bundle.goid(father) if father else 0
    parent_name = bundle.tree(parent_go)['m_Name'] if parent_go else ''
    is_before = bundle.path == a.baseline
    if name == '[5AT ladders]':
        valid = (not bundle.tree(father)['m_Father']['m_PathID']) if is_before else parent_name == '[walkable]'
        if not is_before and valid:
            ancestor = bundle.tree(father)['m_Father']['m_PathID']
            valid = bundle.tree(bundle.goid(ancestor))['m_Name'] == '[colliders]'
        record(valid, ('baseline car-root' if is_before else 'candidate native walkable') + ' exact ladder parent: ' + bundle.pathgo(go))
        data['m_Father'] = 'declared native ladder ownership correction'
        data.pop('m_RootOrder', None)
    # Remove only this declared child's ref from its old/new parent; all other
    # parent child lists still compare in their exact relative order.
    if (not father and name in ('PROTO5AT_template', 'PROTO5AT_tender_template')) or name == '[walkable]':
        data['m_Children'] = [p for p in data['m_Children'] if bundle.tree(bundle.goid(p['m_PathID']))['m_Name'] != '[5AT ladders]']
    if father and parent_name in ('PROTO5AT_template', 'PROTO5AT_tender_template', '[walkable]') and name != '[5AT ladders]' and 'm_RootOrder' in data:
        siblings = bundle.tree(father)['m_Children']
        indices = [p['m_PathID'] for p in siblings]
        # Unity stores this redundant field as zero in some exports, so only
        # derive it when the actual field represents the physical child index.
        if data['m_RootOrder'] == indices.index(obj.path_id):
            kept = [i for i in indices if bundle.tree(bundle.goid(i))['m_Name'] != '[5AT ladders]']
            data['m_RootOrder'] = kept.index(obj.path_id)
    return data

details['scope'] += ' Additional permitted change: both [5AT ladders] folders move from car root to [colliders]/[walkable], with exact trigger poses and all children protected.'
details['normalization'] += ' Ladder paths canonicalize only this specific move; old/new parent child lists omit only the moved folder, with derived sibling indices normalized.'

def canonical_manifest(text):
    # Moving Ladder earlier in the serialized hierarchy changes first-use type
    # order. Preserve the exact class/script row multiset and compare every
    # serialized object's complete fields above; only this derived ordering hash
    # is excluded from text equality.
    if 'ClassTypes:\n' not in text:
        return text
    match = re.search(r'TypeTreeHash:\s*serializedVersion: 2\s*Hash: ([0-9a-f]{32})', text)
    if match:
        text = text[:match.start(1)] + '<derived ordered type hash>' + text[match.end(1):]
    start, end = text.index('ClassTypes:\n') + len('ClassTypes:\n'), text.index('SerializeReferenceClassIdentifiers:')
    rows = re.findall(r'- Class: [0-9]+\n  Script: [^\n]+\n', text[start:end])
    if ''.join(rows) != text[start:end]:
        raise ValueError('Unexpected manifest class schema format')
    return text[:start] + ''.join(sorted(rows)) + text[end:]

details['normalization'] += ' Generated manifest class/script rows compare as an exact multiset; their changed first-use order produces a derived TypeTreeHash. Complete serialized field data, type counts and runtime DLL remain protected.'
tail = source[cut:].replace('return text,asset_hash', 'return canonical_manifest(text),asset_hash')
exec(compile(tail, 'strict_exhaust_and_ladder_audit', 'exec'))
