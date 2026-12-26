#!/usr/bin/env python3
"""Ubuntu collector monitor. Linux only; Python standard library."""
import argparse, datetime as dt, json, os, pathlib, shutil, socket, subprocess, time, urllib.request
from zoneinfo import ZoneInfo
from source_health import collect as source_collect
ROOT = pathlib.Path('/etc/syslog-teams-monitor'); STATE = pathlib.Path('/var/lib/syslog-teams-monitor/state.json')


def read_json(path, default):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except (OSError, ValueError):
        return default

def load_config(path):
    try:
        cfg = json.loads(pathlib.Path(path).read_text())
    except (OSError, ValueError) as exc:
        raise RuntimeError(f'Cannot load configuration {path}: {exc}') from exc
    if not isinstance(cfg, dict) or not isinstance(cfg.get('disks'), dict) or not cfg['disks']:
        raise RuntimeError('Configuration must contain a nonempty disks object')
    return cfg

def grade(value, bounds):
    return 'CRITICAL' if value >= bounds[1] else 'WARNING' if value >= bounds[0] else 'OK'
def check(cfg, state, now):
    checks = {}; metrics = {}; thresholds = cfg.get('thresholds', {})
    for label,path in cfg.get('disks', {}).items():
        key = 'disk:'+label
        if cfg.get('require_mount', {}).get(label) and not os.path.ismount(path):
            checks[key] = {'level':'CRITICAL','detail':'Required mount missing: '+path}; continue
        try:
            fs = os.statvfs(path); used = 100*(fs.f_blocks-fs.f_bfree)/max(fs.f_blocks,1)
            inode = 100*(fs.f_files-fs.f_ffree)/max(fs.f_files,1) if fs.f_files else 0
            checks[key] = {'level':grade(used,thresholds.get('disk',[80,90])),'detail':f'{used:.1f}% used'}
            checks['inode:'+label] = {'level':grade(inode,thresholds.get('inode',[80,90])),'detail':f'{inode:.1f}% used'}
            metrics[key] = used
            hist = state.setdefault('disk_history', {}).setdefault(label, [])
            free = fs.f_bavail*fs.f_frsize; hist.append([now,free]); cutoff=now-float(cfg.get('trend_hours',1))*3600
            hist[:] = [x for x in hist if x[0]>=cutoff][-500:]
            if len(hist)>1 and hist[0][1]>free and now>hist[0][0]:
                rate=(hist[0][1]-free)/(now-hist[0][0]); hours=free/rate/3600
                bounds=thresholds.get('forecast_hours',[24,6]); level='CRITICAL' if hours<=bounds[1] else 'WARNING' if hours<=bounds[0] else 'OK'
                checks['forecast:'+label]={'level':level,'detail':f'Estimated {hours:.1f} hours until full (short-window trend)'}
        except OSError as exc: checks[key]={'level':'CRITICAL','detail':str(exc)}
    try:
        mem={}
        for line in pathlib.Path('/proc/meminfo').read_text().splitlines():
            k,_,v=line.partition(':'); mem[k]=int(v.strip().split()[0])
        used=100*(1-mem['MemAvailable']/mem['MemTotal']); checks['memory']={'level':grade(used,thresholds.get('memory',[85,95])),'detail':f'{used:.1f}% used'}
    except (OSError,KeyError,ValueError): checks['memory']={'level':'UNKNOWN','detail':'Memory metrics unavailable'}
    try:
        load=os.getloadavg()[0]; cpus=os.cpu_count() or 1; pct=100*load/cpus
        checks['cpu_load']={'level':grade(pct,thresholds.get('cpu',[85,95])),'detail':f'1-minute load / cores {pct:.1f}% (not CPU utilization)'}
    except (OSError, AttributeError): checks['cpu_load']={'level':'UNKNOWN','detail':'Load unavailable'}
    for name,enabled in cfg.get('services',{}).items():
        if enabled:
            try:
                p=subprocess.run(['systemctl','is-active',name],capture_output=True,text=True,timeout=10)
                checks['service:'+name]={'level':'OK' if p.returncode==0 else 'CRITICAL','detail':p.stdout.strip() or p.stderr.strip()}
            except (OSError, subprocess.TimeoutExpired) as exc:
                checks['service:'+name]={'level':'UNKNOWN','detail':f'Service status unavailable: {exc}'}
    q=cfg.get('queue',{})
    if q.get('enabled'):
        path=q.get('path','/var/spool/rsyslog')
        try:
            if not os.path.isdir(path):
                raise FileNotFoundError(f'Queue directory missing: {path}')
            total=0
            def walk_error(exc):
                raise exc
            for root, dirs, files in os.walk(path, onerror=walk_error):
                for filename in files:
                    total += os.path.getsize(os.path.join(root,filename))
            size=total/1024**3; checks['queue']={'level':grade(size,q.get('size_gib',[5,10])),'detail':f'{size:.2f} GiB'}
            prev=state.get('queue_sample'); state['queue_sample']=[now,size]
            if prev and now>prev[0]:
                growth=(size-prev[1])*3600/(now-prev[0]); checks['queue_growth']={'level':grade(growth,q.get('growth_gib_per_hour',[1,3])),'detail':f'{growth:.2f} GiB/h'}
        except OSError as exc: checks['queue']={'level':'UNKNOWN','detail':str(exc)}
    rotation=cfg.get('rotation',{})
    if rotation.get('enabled'):
        unit=rotation.get('unit','logrotate.service')
        try:
            p=subprocess.run(['systemctl','show',unit,'--property=ActiveEnterTimestampMonotonic','--value'],capture_output=True,text=True,timeout=10)
            # Service last run requires journal inspection; don't fabricate success from unit state.
            checks['rotation']={'level':'UNKNOWN','detail':'Verify rotation via journalctl for '+unit}
        except OSError: checks['rotation']={'level':'UNKNOWN','detail':'systemctl unavailable'}
    for label,spec in cfg.get('traffic_files',{}).items():
        if not spec.get('enabled'): continue
        try:
            age=(now-os.stat(spec['path']).st_mtime)/60
            checks['archive:'+label]={'level':grade(age,spec.get('age_minutes',[30,60])),'detail':f'{age:.1f} minutes since modification'}
        except OSError as exc: checks['archive:'+label]={'level':'UNKNOWN','detail':str(exc)}
    source_checks, source_state=source_collect(cfg,state.setdefault('source_health_state',{}),now)
    checks.update(source_checks); state['source_health_state']=source_state
    return checks,metrics,state

def card(title, lines, cfg, now):
    zone=ZoneInfo(cfg.get('timezone','Asia/Hong_Kong')); stamp=dt.datetime.fromtimestamp(now,zone).strftime('%Y-%m-%d %H:%M %Z')
    text='\n'.join(lines)
    return {'type':'message','attachments':[{'contentType':'application/vnd.microsoft.card.adaptive','contentUrl':None,'content':{'$schema':'http://adaptivecards.io/schemas/adaptive-card.json','type':'AdaptiveCard','version':'1.4','body':[{'type':'TextBlock','text':title,'weight':'Bolder','wrap':True},{'type':'TextBlock','text':socket.gethostname()+' | '+stamp,'wrap':True},{'type':'TextBlock','text':text,'wrap':True}]}}]}
def webhook():
    env=ROOT/'teams.env'
    try:
        for line in env.read_text().splitlines():
            if line.startswith('TEAMS_WORKFLOW_URL='): return line.split('=',1)[1].strip().strip("'\"")
    except OSError: pass
    return ''
def send(payload):
    url=webhook()
    if not url: raise RuntimeError('TEAMS_WORKFLOW_URL missing')
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=20) as resp: return resp.status

def main():
    p=argparse.ArgumentParser(); p.add_argument('--dry-run',action='store_true'); p.add_argument('--test-teams',action='store_true'); p.add_argument('--summary',action='store_true'); p.add_argument('--config',default=str(ROOT/'config.json')); p.add_argument('--state',default=str(STATE)); a=p.parse_args()
    cfg=load_config(a.config); now=time.time(); old=read_json(a.state,{})
    checks,metrics,state=check(cfg,old,now)
    previous=old.get('levels',{}); current={k:v['level'] for k,v in checks.items()}
    if a.summary:
        if not cfg.get('daily_summary',{}).get('enabled',False): return
        lines=[f'{k}: {v["level"]} - {v["detail"]}' for k,v in sorted(checks.items())]
        payload=card('Daily Syslog Collector Health Summary',lines,cfg,now)
    elif a.test_teams: payload=card('Syslog Monitor Test',['Test notification; no monitoring changes'],cfg,now)
    else:
        changed=[f'{k}: {previous.get(k,"NEW")} -> {v["level"]} ({v["detail"]})' for k,v in checks.items() if v['level'] != 'UNKNOWN' and v['level']!=previous.get(k)]
        payload=card('Syslog Monitor State Changes',changed,cfg,now) if changed else None
    if a.dry_run:
        print(json.dumps({'checks':checks,'notification':payload},indent=2)); return
    if payload:
        try:
            send(payload)
        except Exception as exc:
            # Preserve the previous alert levels so a later run retries the notification.
            # Still persist scan offsets and timestamps to avoid rescanning archives.
            if not a.test_teams:
                target=pathlib.Path(a.state); target.parent.mkdir(parents=True,exist_ok=True)
                temp=target.with_suffix('.tmp'); temp.write_text(json.dumps(state,indent=2)); os.replace(temp,target)
            raise RuntimeError(f'Teams delivery failed: {exc}') from exc
    if not a.test_teams:
        state['levels']={**previous,**{k:v for k,v in current.items() if v!='UNKNOWN'}}
        target=pathlib.Path(a.state); target.parent.mkdir(parents=True,exist_ok=True)
        temp=target.with_suffix('.tmp'); temp.write_text(json.dumps(state,indent=2)); os.replace(temp,target)
if __name__=='__main__': main()
