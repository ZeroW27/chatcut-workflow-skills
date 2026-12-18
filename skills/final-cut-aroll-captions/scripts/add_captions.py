"""Add a final-timeline SRT to an already cut simple FCPXML project."""
import argparse
import hashlib
import json
import re
import subprocess
import uuid
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
from urllib.parse import unquote, urlsplit


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def time(node, key):
    raw = node.get(key, '0s')
    check(raw.endswith('s'), raw)
    return F(raw[:-1])


def seconds(value):
    return f'{value}s'


def parse_srt(raw):
    def stamp(t):
        h, m, s, ms = map(int, re.split('[:,]', t))
        check(m < 60 and s < 60, t)
        return h*3600 + m*60 + s + F(ms, 1000)
    pattern = r'(\d{2,}:[0-5]\d:[0-5]\d,\d{3})'
    last = F(0)
    for n, block in enumerate(re.split(r'\n[ \t]*\n+', raw.decode('utf-8-sig').replace('\r\n','\n').strip()), 1):
        lines = block.splitlines()
        check(len(lines) >= 3 and lines[0].strip().isdigit(), f'SRT block {n}')
        match = re.fullmatch(pattern+r'\s*-->\s*'+pattern, lines[1].strip())
        check(match, f'SRT timestamp {n}')
        a, b = map(stamp, match.groups())
        body = '\n'.join(lines[2:]).strip()
        check(last <= a < b and body and '-->' not in body, f'SRT overlap/invalid {n}')
        yield a, b, body
        last = b


def xml_bytes(root):
    return b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'+ET.tostring(root, encoding='utf-8')


def validate(root):
    data = xml_bytes(root)
    tree = ET.fromstring(data)
    ids = [e.get('id') for e in tree.iter() if 'id' in e.attrib]
    check(len(ids) == len(set(ids)), 'duplicate IDs')
    refs = {e.get('ref') for e in tree.iter() if 'ref' in e.attrib}
    check(not refs.difference(ids), 'missing references')
    media = [urlsplit(e.get('src')) for e in tree.findall('.//media-rep')]
    for u in media:
        check(u.scheme == 'file' and u.netloc in ('','localhost') and Path(unquote(u.path)).is_file(), 'missing media '+u.path)
    version = tree.attrib['version']
    check(re.fullmatch(r'1\.\d+', version), 'version')
    dtd = 'FCPXMLv'+version.replace('.','_')+'.dtd'
    dirs = [app/'Contents/Frameworks/Interchange.framework/Versions/A/Resources' for app in Path('/Applications').glob('Final Cut Pro*.app')]
    folder = next((d for d in dirs if (d/dtd).is_file()), None)
    check(folder, 'matching FCP DTD unavailable')
    subprocess.run(['xmllint','--nonet','--noout','--dtdvalid',dtd,'-'],cwd=folder,input=data,check=True)
    return data


def attach(root, raw):
    projects = root.findall('.//project')
    check(len(projects)==1, 'one project required')
    project = projects[0]
    seq = project.find('sequence')
    spine = seq.find('spine')
    check(len(spine)>0 and not root.findall('.//caption'), 'empty or existing captions')
    fmt = root.find("./resources/format[@id='%s']" % seq.attrib['format'])
    frame = time(fmt,'frameDuration')
    origin = time(seq,'tcStart')
    duration = time(seq,'duration')
    check(frame>0 and duration>0, 'timebase')
    cursor = F(0)
    for c in spine:
        check(c.tag in ('ref-clip','asset-clip') and c.get('enabled','1')=='1', 'unsupported spine')
        check(all(e.tag in ('adjust-transform','adjust-conform','adjust-volume') for e in c), 'complex outer clip')
        check(time(c,'offset')==origin+cursor and time(c,'duration')>0, 'non-contiguous cuts')
        check(all(time(c,k)%frame==0 for k in ('offset','start','duration')), 'off-grid cut')
        cursor += time(c,'duration')
    check(cursor==duration, 'duration mismatch')
    original = ET.tostring(seq).rstrip()
    project.set('uid',str(uuid.uuid4()).upper())
    project.set('name',project.get('name','A-roll')+'｜剪辑字幕')
    project.attrib.pop('modDate',None)
    rows = []
    host = 0
    worst = F(0)
    for n,(a,b,body) in enumerate(parse_srt(raw),1):
        start, end = (int(t/frame+F(1,2))*frame for t in (a,b))
        check(start < end <= duration, f'empty or outside timeline at {n}')
        worst = max(worst,abs(a-start),abs(b-end))
        while host+1<len(spine) and time(spine[host+1],'offset')<=origin+start:
            host += 1
        c = spine[host]
        local = time(c,'start') + origin + start - time(c,'offset')
        key = f'cutCaption{n}'
        cap = ET.SubElement(c,'caption',lane='1',offset=seconds(local),name=body,
                            start='3600s',duration=seconds(end-start),role='SRT?captionFormat=SRT.cmn-Hans')
        ET.SubElement(ET.SubElement(cap,'text',placement='bottom'),'text-style',ref=key).text=body
        ET.SubElement(ET.SubElement(cap,'text-style-def',id=key),'text-style',fontColor='1 1 1 1')
        rows.append((start,end,body))
    parsed = ET.fromstring(xml_bytes(seq))
    back = []
    for c in parsed.find('spine'):
        for cap in c.findall('caption'):
            a = time(c,'offset')-origin+time(cap,'offset')-time(c,'start')
            back.append((a,a+time(cap,'duration'),cap.findtext('text/text-style')))
            c.remove(cap)
    check(back == rows and ET.tostring(parsed)==original, 'caption roundtrip or cut change')
    return dict(cuts=len(spine),captions=len(rows),frame=seconds(frame),duration=seconds(duration),
                worst_ms=round(float(worst*1000),4),cross_cut=sum(any(a<time(c,'offset')-origin<b for c in spine) for a,b,_ in rows))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--srt',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args = p.parse_args()
    src = args.input/'Info.fcpxml' if args.input.is_dir() else args.input
    check(not args.out.exists() and not any(x.suffix in ('.fcpxmld','.fcpbundle') for x in args.out.resolve().parents) and args.out.suffix not in ('.fcpxmld','.fcpbundle'), 'unsafe output')
    base, raw = src.read_bytes(),args.srt.read_bytes()
    root = ET.fromstring(base)
    check(not root.findall('.//data'), 'external bundle resources require review')
    clean = validate(root)
    resource = ET.tostring(root.find('resources'))
    report = attach(root,raw)
    edited = validate(root)
    check(resource==ET.tostring(root.find('resources')), 'resource change')
    check(src.read_bytes()==base and args.srt.read_bytes()==raw,'input changed')
    report.update(source_sha256=hashlib.sha256(base).hexdigest(),srt_sha256=hashlib.sha256(raw).hexdigest())
    args.out.mkdir(parents=True,exist_ok=False)
    for name,data in [('纯口播',clean),('带剪辑字幕',edited)]:
        folder=args.out/(name+'.fcpxmld')
        folder.mkdir()
        (folder/'Info.fcpxml').write_bytes(data)
    (args.out/'剪辑字幕.srt').write_bytes(raw)
    (args.out/'检查.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)


if __name__=='__main__':
    main()
