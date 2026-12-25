#!/usr/bin/env python3
"""Read-only Ubuntu syslog monitoring with Teams Workflows alerts and daily summaries."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from zoneinfo import ZoneInfo

DEFAULT_CONFIG = '/etc/syslog-teams-monitor/config.json'
DEFAULT_STATE = '/var/lib/syslog-teams-monitor/state.json'

def run(argv, timeout=10):
    try:
        p = subprocess.run(argv, text=True, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return 99, ''

def level(n, warning, critical):
    return 'critical' if n >= critical else 'warning' if n >= warning else 'ok'

def cpu_pct():
    def sample():
        with open('/proc/stat') as f:
            v = [int(x) for x in f.readline().split()[1:]]
        return sum(v), v[3]+v[4]
    a, idle_a = sample()
    time.sleep(.3)
    b, idle_b = sample()
    return max(0., min(100., 100*(1-(idle_b-idle_a)/(b-a)))) if b>a else 0.

def read_config(path):
    with open(path) as f: cfg = json.load(f)
    for k in ('disks','services','thresholds'):
        if k not in cfg: raise ValueError('Missing configuration key: '+k)
    return cfg

def collect(cfg, previous, now):
    checks, metrics = {}, {}
    history = dict(previous.get('history', {}))
    thresholds = cfg['thresholds']
    def put(key, status, text): checks[key] = {'status':status, 'message':text}
    def trend(key, bytes_now):
        old = history.get(key)
        if not old:
            history[key] = {'timestamp':now,'bytes':bytes_now}
            return None
        hours = (now-old['timestamp'])/3600
        if hours < cfg.get('trend_hours',1): return None
        rate = (bytes_now-old['bytes'])/1073741824/hours
        history[key] = {'timestamp':now,'bytes':bytes_now}
        return rate
    for label, path in cfg['disks'].items():
        key = 'disk:'+label
        if cfg.get('require_mount',{}).get(label,False) and not os.path.ismount(path):
            put(key,'critical',f'{label}: expected mount missing: {path}')
            continue
        try:
            fs = os.statvfs(path)
            capacity, free = fs.f_blocks*fs.f_frsize, fs.f_bavail*fs.f_frsize
            if not capacity: raise OSError('zero filesystem capacity')
            used = 100*(1-free/capacity)
            inodes = 100*(1-fs.f_favail/fs.f_files) if fs.f_files else 0
            put(key,level(used,*thresholds['disk']),f'{label} {path}: {used:.1f}% unavailable, {free/1073741824:.1f} GiB available')
            put('inode:'+label,level(inodes,*thresholds['inode']),f'{label} inodes: {inodes:.1f}% used')
            metrics[key]={'used_pct':round(used,1),'available_gib':round(free/1073741824,2)}
            rate = trend('free:'+label,free)
            if rate is not None and rate<0:
                hours=free/1073741824/(-rate)
                metrics[key]['hours_to_full']=round(hours,1)
                w,c=thresholds['forecast_hours']
                status='critical' if hours<=c else 'warning' if hours<=w else 'ok'
                put('forecast:'+label,status,f'{label}: estimated {hours:.1f} hours to full at {-rate:.2f} GiB/hour')
        except OSError as exc:
            put(key,'critical',f'{label}: filesystem unavailable: {exc}')
    for service,enabled in cfg['services'].items():
        if enabled:
            rc,out=run(['systemctl','is-active',service])
            put('service:'+service,'ok' if rc==0 and out=='active' else 'critical',f'{service}: {out or "unavailable"}')
    try:
        with open('/proc/meminfo') as f:
            mem={k:int(v.split()[0]) for k,v in (line.split(':',1) for line in f)}
        used=100*(1-mem['MemAvailable']/mem['MemTotal'])
        put('memory',level(used,*thresholds['memory']),f'Memory: {used:.1f}% used')
        metrics['memory_pct']=round(used,1)
    except (OSError,ValueError,KeyError,ZeroDivisionError):put('memory','warning','Memory measurement unavailable')
    try:
        cpu=cpu_pct()
        put('cpu',level(cpu,*thresholds['cpu']),f'CPU instantaneous sample: {cpu:.1f}%')
        metrics['cpu_pct']=round(cpu,1)
    except (OSError,ValueError,IndexError):put('cpu','warning','CPU measurement unavailable')
    q=cfg.get('queue',{})
    if q.get('enabled',False):
        path=q['path']
        try:
            if not os.path.isdir(path):raise OSError('directory missing')
            total=0
            for root,dirs,files in os.walk(path,followlinks=False):
                for name in files:
                    try:
                        fpath=os.path.join(root,name)
                        if not os.path.islink(fpath):total+=os.stat(fpath).st_size
                    except OSError:pass
            gib=total/1073741824
            put('queue:size',level(gib,*q['size_gib']),f'Queue directory {path}: {gib:.2f} GiB')
            metrics['queue_gib']=round(gib,3)
            rate=trend('queue',total)
            if rate is not None:
                put('queue:growth',level(rate,*q['growth_gib_per_hour']),f'Queue directory net growth: {rate:.2f} GiB/hour')
        except OSError as exc:put('queue:size','warning',f'Queue measurement unavailable: {exc}')
    r=cfg.get('rotation',{})
    if r.get('enabled',False):
        rc,out=run(['systemctl','show',r['unit'],'-p','Result','-p','ExecMainStatus','-p','ExecMainExitTimestamp','--no-pager'])
        props=dict(line.split('=',1) for line in out.splitlines() if '=' in line)
        try:
            stamp=props.get('ExecMainExitTimestamp','')
            if rc or not stamp or stamp=='n/a':raise ValueError('no execution timestamp')
            # systemctl formats timestamps in server local time, with weekday and timezone.
            # Use the actual weekday, date, and time fields.
            local=dt.datetime.strptime(' '.join(stamp.split()[:3]),'%a %Y-%m-%d %H:%M:%S')
            age=(dt.datetime.now()-local).total_seconds()/3600
            failed=props.get('Result')!='success' or props.get('ExecMainStatus')!='0'
            put('rotation','critical' if failed or age>r['max_age_hours'] else 'ok',
                f'{r["unit"]}: result={props.get("Result")}, exit={props.get("ExecMainStatus")}, last run {age:.1f}h ago')
        except (ValueError,TypeError):put('rotation','warning',f'{r["unit"]}: cannot verify last execution; check timer/journal')
    for name,source in cfg.get('traffic_files',{}).items():
        if not source.get('enabled',False):continue
        try:
            age=(now-os.stat(source['path']).st_mtime)/60
            status=level(age,*source['age_minutes'])
            put('archive:'+name,status,f'{name}: archive last modified {age:.1f} minutes ago')
        except OSError as exc:put('archive:'+name,'critical',f'{name}: archive inaccessible: {exc}')
    return checks,metrics,history

def card_payload(title,hostname,lines,now,tz):
    clock=dt.datetime.fromtimestamp(now,ZoneInfo(tz)).strftime('%Y-%m-%d %H:%M %Z')
    card={'type':'AdaptiveCard','$schema':'http://adaptivecards.io/schemas/adaptive-card.json','version':'1.4','body':[
        {'type':'TextBlock','text':title,'weight':'Bolder','size':'Large'},
        {'type':'TextBlock','text':hostname+' | '+clock,'wrap':True},
        {'type':'TextBlock','text':'\n'.join(lines[:25]),'wrap':True}]}
    return {'type':'message','attachments':[{'contentType':'application/vnd.microsoft.card.adaptive','contentUrl':None,'content':card}]}

def post(payload):
    url=os.environ.get('TEAMS_WORKFLOW_URL')
    if not url:raise RuntimeError('TEAMS_WORKFLOW_URL not configured')
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=20) as resp:
        if not 200<=resp.status<300:raise RuntimeError('Teams webhook HTTP '+str(resp.status))

def save(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.monitor-')
    try:
        with os.fdopen(fd,'w') as f:json.dump(obj,f,indent=2)
        os.chmod(tmp,0o600);os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',default=DEFAULT_CONFIG)
    parser.add_argument('--state',default=DEFAULT_STATE)
    parser.add_argument('--mode',choices=['check','summary'],default='check')
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--test-alert',action='store_true')
    args=parser.parse_args()
    cfg=read_config(args.config)
    try:
        with open(args.state) as f:prev=json.load(f)
    except (OSError,ValueError):prev={}
    now=time.time();host=socket.gethostname();tz=cfg.get('timezone','Asia/Hong_Kong')
    checks,metrics,history=collect(cfg,prev,now)
    statuses={key:item['status'] for key,item in checks.items()}
    for key,status in prev.get('statuses',{}).items():
        if key.startswith(('forecast:','queue:growth')) and key not in statuses and status!='ok':
            checks[key]={'status':'ok','message':key+' no longer in alert condition'}
            statuses[key]='ok'
    changes=[]
    for key,item in checks.items():
        old=prev.get('statuses',{}).get(key,'ok')
        if item['status']!=old:
            changes.append(('RECOVERED' if item['status']=='ok' else item['status'].upper())+' | '+item['message'])
    report={'hostname':host,'checks':checks,'metrics':metrics,'changes':changes}
    print(json.dumps(report,indent=2))
    if args.dry_run:return
    if args.test_alert:
        post(card_payload('TEST: Syslog Monitor',host,['Test notification only. No alert state changed.'],now,tz));return
    if args.mode=='summary':
        settings=cfg.get('daily_summary',{})
        if not settings.get('enabled',False):print('Daily summary disabled');return
        day=dt.datetime.fromtimestamp(now,ZoneInfo(tz)).date().isoformat()
        if prev.get('last_summary_date')==day:print('Already sent today');return
        counts={s:sum(v['status']==s for v in checks.values()) for s in ('ok','warning','critical')}
        lines=[f"Checks: {counts['ok']} OK, {counts['warning']} warning, {counts['critical']} critical"]
        for key,item in checks.items():
            if key.startswith(('disk:','service:','queue:size','rotation','cpu','memory')) or item['status']!='ok':
                lines.append(item['status'].upper()+' | '+item['message'])
        try:post(card_payload('Daily Syslog Collector Health Summary',host,lines,now,tz))
        except Exception as exc:print('Delivery failed; state unchanged: '+str(exc),file=sys.stderr);sys.exit(2)
        prev['last_summary_date']=day
        save(args.state,prev)
        return
    if changes:
        try:post(card_payload('Syslog Collector Alert',host,changes,now,tz))
        except Exception as exc:print('Delivery failed; state unchanged: '+str(exc),file=sys.stderr);sys.exit(2)
    save(args.state,{'statuses':statuses,'history':history,'updated':now,'last_summary_date':prev.get('last_summary_date')})

if __name__=='__main__':main()
