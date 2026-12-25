"""Incremental per-device health checks of local syslog archives; read-only."""
import os
import re


def collect_source_health(config, previous, now):
    if not config.get('enabled', False):
        return {}, previous
    limit = int(config.get('max_bytes_per_file_per_run', 4194304))
    if not 4096 <= limit <= 67108864:
        raise ValueError('scan limit must be 4096..67108864 bytes')
    files, devices = config.get('files', {}), config.get('devices', {})
    old_files, old_devices = previous.get('files', {}), previous.get('devices', {})
    new_files, new_devices, checks = {}, {}, {}
    matched, incomplete, unreadable = set(), set(), set()
    patterns = {}
    for name, item in devices.items():
        if not item.get('enabled', True):
            continue
        if item['file'] not in files:
            raise ValueError(f'{name}: unknown archive alias')
        patterns[name] = re.compile(item['pattern'], re.IGNORECASE)
    for alias, path in files.items():
        names = [n for n in patterns if devices[n]['file'] == alias]
        if not names:
            continue
        try:
            st = os.stat(path)
            if not os.path.isfile(path):
                raise OSError('not a regular file')
            identity = [st.st_dev, st.st_ino]
            old = old_files.get(alias)
            if old is None:
                new_files[alias] = {'identity': identity, 'offset': st.st_size}
                continue  # baseline at EOF; historical data is not new traffic
            start = int(old['offset'])
            if old['identity'] != identity or st.st_size < start:
                start = 0  # rotation/truncation
            pending = st.st_size - start
            if pending > limit:
                incomplete.update(names)
                start = st.st_size - limit
            with open(path, 'rb') as f:
                f.seek(start)
                chunk = f.read(limit)
                end = f.tell()
            new_files[alias] = {'identity': identity, 'offset': end}
            if pending > limit and start > 0:
                chunk = chunk.partition(b'\n')[2]
            for line in chunk.splitlines():
                text = line.decode('utf-8', errors='replace')
                for name in names:
                    if name not in matched and patterns[name].search(text):
                        matched.add(name)
        except OSError:
            unreadable.update(names)
            if alias in old_files:
                new_files[alias] = old_files[alias]
    for name, item in devices.items():
        if name not in patterns:
            continue
        old = old_devices.get(name, {})
        since = old.get('monitoring_since', now)
        seen = now if name in matched else old.get('last_seen')
        new_devices[name] = {'monitoring_since': since, 'last_seen': seen}
        if name in unreadable:
            status, message = 'critical', 'archive unavailable'
        elif name in incomplete:
            status, message = 'warning', 'scan limit exceeded; absence cannot be established'
        else:
            minutes = max(0, (now - (seen if seen is not None else since)) / 60)
            warn, critical = item['silence_minutes']
            status = 'critical' if minutes >= critical else 'warning' if minutes >= warn else 'ok'
            message = f'no newly observed matching logs for {minutes:.0f} minutes'
        checks['source:' + name] = {'status': status, 'message': f'{name}: {message}'}
    return checks, {'files': new_files, 'devices': new_devices}
