"""Incremental per-device archive monitor. No external dependencies."""
import os, re

def collect(cfg, state, now):
    checks = {}; section = cfg.get('source_health', {})
    if not section.get('enabled', False): return checks, state
    offsets = state.setdefault('files', {}); last = state.setdefault('last_seen', {})
    cap = int(section.get('max_bytes_per_file_per_run', 4194304)); seen = {}; incomplete = set()
    for name, path in section.get('files', {}).items():
        try:
            st = os.stat(path); old = offsets.get(name, {}); pos = old.get('offset', 0)
            if old.get('inode') != st.st_ino or st.st_size < pos: pos = 0
            backlogged = st.st_size - pos > cap
            if cap <= 0:
                incomplete.add(name)
                continue
            with open(path, 'rb') as f:
                f.seek(pos); blob = f.read(cap); end = f.tell()
            # Consume only complete lines, keeping partial line for next run.
            cut = blob.rfind(b'\n')
            if cut >= 0:
                text = blob[:cut+1].decode('utf-8', 'replace'); end = pos + cut + 1
            else: text = ''; end = pos
            seen[name] = text
            offsets[name] = {'inode': st.st_ino, 'offset': end}
            if backlogged or end < st.st_size:
                incomplete.add(name)
        except (OSError, ValueError):
            incomplete.add(name)
    for device, spec in section.get('devices', {}).items():
        if not spec.get('enabled', True): continue
        filekey = spec.get('file'); key = 'source:' + device
        if filekey not in seen:
            checks[key] = {'level':'UNKNOWN','detail':'Archive unreadable or scan backlog; silence cannot be determined'}
            continue
        try: match = re.search(spec['pattern'], seen[filekey], re.MULTILINE) is not None
        except (re.error, KeyError):
            checks[key] = {'level':'UNKNOWN','detail':'Invalid or missing device regex'}; continue
        if match: last[device] = now
        if filekey in incomplete:
            checks[key] = {'level':'UNKNOWN','detail':'Archive scan backlog; processing incrementally'}
            continue
        if device not in last:
            checks[key] = {'level':'UNKNOWN','detail':'No baseline observed yet'}; continue
        age = (now - last[device])/60
        warn, crit = spec.get('silence_minutes', [60,180]); level = 'CRITICAL' if age >= crit else 'WARNING' if age >= warn else 'OK'
        checks[key] = {'level':level,'detail':f'Last observed {age:.1f} minutes ago'}
    return checks, state
