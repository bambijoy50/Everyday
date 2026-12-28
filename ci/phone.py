import subprocess, sys, time, re, json, datetime
import xml.etree.ElementTree as ET
OUT = sys.argv[1]; P = 'com.everyday.habits'; bad = []
log = open(OUT + '/log.txt', 'w')
def say(*a): print(*a, flush=True); print(*a, file=log, flush=True)
def sh(c, inp=None): return subprocess.run(['adb', 'shell', c], input=inp, capture_output=True, text=True).stdout
def check(n, ok, extra=''): say('PASS' if ok else 'FAIL', n, extra); ok or bad.append(n)
def shot(n): open(f'{OUT}/{n}.png', 'wb').write(subprocess.run(['adb', 'exec-out', 'screencap', '-p'], capture_output=True).stdout)
def nodes():
    sh('uiautomator dump /sdcard/u.xml'); x = sh('cat /sdcard/u.xml')
    try: return list(ET.fromstring(x[x.index('<?xml'):]).iter('node'))
    except Exception: return []
def tap(pat, tries=12):
    for _ in range(tries):
        for n in nodes():
            if re.search(pat, n.get('text') or '') or re.search(pat, n.get('content-desc') or ''):
                a, b, c, d = map(int, re.findall(r'\d+', n.get('bounds')))
                if c > a and d > b: sh(f'input tap {(a+c)//2} {(b+d)//2}'); time.sleep(1.5); return True
        time.sleep(1.5)
    say('  not on screen:', pat, [n.get('text') or n.get('content-desc') for n in nodes()][:40]); return False
PREF = f'/data/data/{P}/shared_prefs/habits.xml'
def saved():
    x = sh(f'run-as {P} cat {PREF}')
    try: return json.loads(ET.fromstring(x[x.index('<?xml'):]).find('string').text)['habits']
    except Exception as e: say('  no saved data', e, x[:200]); return []
def alarms(): return re.findall(r'tag=\*walarm\*:' + re.escape(P) + r'.REMIND|act=' + re.escape(P) + r'\.REMIND', sh('dumpsys alarm | grep -v -i "last\\|history"'))
def main():
    subprocess.run(['adb', 'install', '-r', 'app/build/outputs/apk/debug/app-debug.apk'], check=True)
    subprocess.run(['adb', 'logcat', '-c'])
    sh('settings put system screen_off_timeout 1800000')
    sh('settings put global hide_error_dialogs 1'); time.sleep(45); tap('^Wait$', 1)  # let a slow virtual phone settle
    sh(f'am start -W -n {P}/.MainActivity'); time.sleep(8); shot('1-first-open')
    check('suggestion opens form', tap('^Read$')); shot('2-form')
    check('save habit', tap('^Save habit$')); check('tick habit', tap('^Read')); time.sleep(1); shot('3-ticked')
    h = saved(); check('habit and tick saved', len(h) == 1 and len(h[0]['done']) == 1, h)
    check('progress tab', tap('^Progress$')); shot('4-progress'); check('badges tab', tap('^Badges$')); shot('5-badges')
    sh('input keyevent BACK'); time.sleep(1); check('back returns to Today', any('Add habit' in (n.get('text') or '') for n in nodes()))
    # Give the habit a reminder about three minutes out and un-tick it
    sh(f'am force-stop {P}')
    now = datetime.datetime.strptime(sh('date "+%Y-%m-%d %H:%M:%S"').strip(), '%Y-%m-%d %H:%M:%S')
    due = (now + datetime.timedelta(minutes=4)).replace(second=0)
    h[0].update(time=due.strftime('%H:%M'), done={}, days=[0,1,2,3,4,5,6])
    j = json.dumps({'v': 1, 'habits': h}).replace('&', '&amp;').replace('"', '&quot;')
    sh(f"run-as {P} sh -c 'cat > {PREF}'", f"<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map><string name=\"json\">{j}</string></map>\n")
    check('no alarm while stopped', not alarms())
    sh(f'am start -W -n {P}/.MainActivity'); time.sleep(5)
    check('edit', tap('^Edit')); check('save with reminder', tap('^Save habit$')); time.sleep(1); shot('6-permission')
    if int(sh('getprop ro.build.version.sdk')) >= 33: check('Android asks to allow notifications', tap('^Allow$'))
    check('alarm set', bool(alarms()))
    sh('input keyevent HOME'); sh(f'am kill {P}')
    say('due', due, 'phone time', sh('date').strip()); got = None
    for _ in range(80):
        if re.search(r'NotificationRecord\(.*pkg=' + re.escape(P), sh('dumpsys notification --noredact')):
            got = datetime.datetime.strptime(sh('date "+%Y-%m-%d %H:%M:%S"').strip(), '%Y-%m-%d %H:%M:%S'); break
        time.sleep(4)
    late = (got - due).total_seconds() if got else None
    check('reminder rang with app closed', got is not None, f'{late} s after due'); check('reminder on time', got is not None and -1 <= late < 30)
    sh('cmd statusbar expand-notifications'); time.sleep(3); shot('7-reminder')
    if not tap('(?i)^mark done$', 3): tap('Expand', 2); tap('(?i)^mark done$', 3)
    time.sleep(2); h = saved(); check('Mark done saved', bool(h) and len(h[0]['done']) == 1, h)
    check('notification cleared', not re.search(r'NotificationRecord\(.*pkg=' + re.escape(P), sh('dumpsys notification --noredact')))
    check('next alarm set', bool(alarms()))
    sh('cmd statusbar collapse'); sh(f'am start -W -n {P}/.MainActivity'); time.sleep(4); shot('8-after')
    sh('cmd uimode night yes'); time.sleep(4); shot('9-dark')
    # Restart: alarms are dropped, then the boot message must set them again
    sh(f'am force-stop {P}'); check('alarms dropped', not alarms())
    subprocess.run(['adb', 'root']); time.sleep(5)
    sh(f'am broadcast -f 0x20 -a android.intent.action.BOOT_COMPLETED -p {P}'); time.sleep(4); check('alarm restored after restart', bool(alarms()))
    crash = subprocess.run(['adb', 'logcat', '-d', '-s', 'AndroidRuntime:E', 'chromium:E'], capture_output=True, text=True).stdout
    open(OUT + '/logcat.txt', 'w').write(crash); check('no crashes', 'FATAL EXCEPTION' not in crash or P not in crash)
try: main()
except Exception as e: say('ERROR', repr(e)); bad.append('error'); shot('error')
say('RESULT', 'FAILED: ' + ', '.join(bad) if bad else 'ALL PASSED'); sys.exit(bool(bad))
