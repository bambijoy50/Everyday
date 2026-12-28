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
def alarms(): return re.findall(r'RTC_WAKEUP #\d+: Alarm\{[^\n]*' + re.escape(P), sh('dumpsys alarm'))
def icon():
    x = sh(f'cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER {P}')
    return sorted(set(re.findall(r'Icon_\w+|MainActivity', x)))
def leave(): sh('input keyevent HOME'); time.sleep(4)
def drawer(n): leave(); sh('input swipe 540 1900 540 400 300'); time.sleep(3); shot(n); sh('input keyevent HOME'); time.sleep(1)
def put(h):
    sh(f'am force-stop {P}'); j = json.dumps({'v': 1, 'habits': h}).replace('&', '&amp;').replace('"', '&quot;')
    sh(f"run-as {P} sh -c 'cat > {PREF}'", f"<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map><string name=\"json\">{j}</string></map>\n")
def clock(d): sh(f"date {d.strftime('%m%d%H%M%Y.%S')}"); sh(f'am broadcast -a android.intent.action.TIME_SET -p {P}'); time.sleep(5)
def widget(base):
    # Widget
    b = (base + datetime.timedelta(days=10)); clock(b)
    def hist(n): t = b.date(); put([dict(id='seed1', name='Read', color=1, days=[0,1,2,3,4,5,6], time='', created=str(t - datetime.timedelta(n)), at=1, gone='', done={str(t - datetime.timedelta(i)): 1 for i in range(1, n + 1)})]); sh(f'am start -W -n {P}/.MainActivity'); time.sleep(6)
    def number():
        for _ in range(3):  # the launcher may have put it on a later page
            g = [n.get('text') for n in nodes() if n.get('resource-id') == P + ':id/number']
            if g: return g
            sh('input swipe 900 1000 150 1000 200'); time.sleep(2)
        return []
    hist(127); tap('^Progress$')
    for _ in range(4): sh('input swipe 540 1700 540 500 300'); time.sleep(1)
    shot('w0-button'); check('Add widget button', tap('^Add widget$')); time.sleep(3); shot('w1-add')
    check('launcher adds it', tap('^Add automatically$' if int(sh('getprop ro.build.version.sdk')) < 33 else '(?i)^add to home screen$')); time.sleep(3); shot('w1b-after')
    dump = lambda w: say(' ', w, [l.strip()[:140] for l in sh('dumpsys appwidget').splitlines() if 'StreakWidget' in l or 'id=' in l][:8])
    dump('right after:'); leave(); dump('after home:'); open(OUT + '/launcher.txt', 'w').write(subprocess.run(['adb', 'logcat', '-d', '-v', 'time'], capture_output=True, text=True, errors='replace').stdout[-400000:]); shot('w2a-page1'); n = number(); shot('w2-home'); say('  bound:', [l.strip()[:160] for l in sh('dumpsys appwidget').splitlines() if 'StreakWidget' in l]); say('  icon now', icon()); time.sleep(32); say('  icon after hold', icon()); sh('input keyevent HOME'); time.sleep(2); check('widget shows 127', n == ['127'], n)
    sh(f'am start -W -n {P}/.MainActivity'); time.sleep(4); tap('^Today$'); check('tick', tap('^Read')); sh('input keyevent HOME'); time.sleep(1.5)
    n = number(); check('widget shows 128 after tick', n == ['128'], n); shot('w3-ticked')
    box = next((list(map(int, re.findall(r'\d+', n.get('bounds')))) for n in nodes() if n.get('resource-id') == P + ':id/number'), None)
    if box:
        x, y = (box[0]+box[2])//2, (box[1]+box[3])//2; sh(f'input tap {x} {y}'); time.sleep(4)
        check('tapping widget opens app', P in sh('dumpsys activity activities | grep -i resumed')); leave()
    for n, want in ((365, '365'), (999, '999'), (1004, '999+')): hist(n); leave(); g = number(); check(f'{n} days', g == [want], g); shot(f'w4-{n}')
    hist(127); leave(); clock(b + datetime.timedelta(days=1, hours=0)); n = number(); check('frozen by itself', n == ['127'], n); shot('w5-frozen')
    clock(b + datetime.timedelta(hours=9)); number(); shot('w6-late')
    if box and int(sh('getprop ro.build.version.sdk')) >= 33:  # stretch it to the full width of the screen
        sh(f'input swipe {x} {y} {x} {y} 1500'); time.sleep(2); shot('w7-handles')
        for edge in range(box[2] + 20, box[2] + 110, 15):
            sh(f'input swipe {edge} {y} {1060 if edge < 700 else 1079} {y} 900'); time.sleep(1.5)
            t = [n.get('text') for n in nodes()]
            if 'days in a row' in t: break
        sh('input keyevent HOME'); time.sleep(2); t = [n.get('text') for n in nodes()]
        check('wide layout has message', 'days in a row' in t, [i for i in t if i]); shot('w8-wide')
def only_widget():
    subprocess.run(['adb', 'install', '-r', 'app/build/outputs/apk/debug/app-debug.apk'], check=True); subprocess.run(['adb', 'root']); time.sleep(5); subprocess.run(['adb', 'wait-for-device'])
    sh('settings put system screen_off_timeout 1800000'); sh('settings put global hide_error_dialogs 1'); sh('settings put global auto_time 0'); time.sleep(40)
    sh(f'pm grant {P} android.permission.POST_NOTIFICATIONS'); sh(f'am start -W -n {P}/.MainActivity'); time.sleep(8); tap('^Read$'); tap('^Save habit$'); leave()
    widget(datetime.datetime(2026, 12, 28, 10, 0))
def main():
    subprocess.run(['adb', 'install', '-r', '/tmp/old.apk'], check=True)
    subprocess.run(['adb', 'logcat', '-c'])
    sh('settings put system screen_off_timeout 1800000')
    sh('settings put global hide_error_dialogs 1'); time.sleep(45); tap('^Wait$', 1)  # let a slow virtual phone settle
    sh(f'am start -W -n {P}/.MainActivity'); time.sleep(8); shot('1-first-open')
    check('suggestion opens form', tap('^Read$')); shot('2-form')
    check('save habit', tap('^Save habit$')); check('tick habit', tap('^Read')); time.sleep(1); shot('3-ticked')
    leave(); subprocess.run(['adb', 'install', '-r', 'app/build/outputs/apk/debug/app-debug.apk'], check=True); time.sleep(6)
    check('upgrade sets icon by itself', icon() == ['Icon_done_1'], icon())
    sh(f'am start -W -n {P}/.MainActivity'); time.sleep(5); shot('3b-upgraded')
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
    sh(f'am force-stop {P}'); check('alarms dropped', not alarms(), alarms())
    subprocess.run(['adb', 'root']); time.sleep(5); subprocess.run(['adb', 'wait-for-device'])
    sh(f'am broadcast -f 0x20 -a android.intent.action.BOOT_COMPLETED -p {P}'); time.sleep(4); check('alarm restored after restart', bool(alarms()))
    # Streak, freeze and icon through a few days
    sh('settings put global auto_time 0'); base = datetime.datetime(2026, 12, 28, 10, 0)
    day = lambda n: (base + datetime.timedelta(days=n)).strftime('%Y-%m-%d')
    clock(base); put([dict(id='seed1', name='Read', color=1, days=[0,1,2,3,4,5,6], time='', created=day(-6), at=1, gone='', done={day(-i): 1 for i in range(1, 7)})])
    sh(f'am start -W -n {P}/.MainActivity'); time.sleep(5); leave(); check('icon waits at 6', icon() == ['Icon_wait_6'], icon()); drawer('a-wait')
    sh(f'am start -W -n {P}/.{icon()[0]}'); time.sleep(5); check('opens from icon and ticks', tap('^Read')); time.sleep(1); shot('b-freeze-earned')
    check('icon unchanged while open', icon() == ['Icon_wait_6'], icon()); leave(); check('icon done at 7', icon() == ['Icon_done_7'], icon()); drawer('c-done')
    clock(base + datetime.timedelta(days=1, hours=9)); check('icon late at 7 pm', icon() == ['Icon_late_7'], icon()); drawer('d-late')
    clock(base + datetime.timedelta(days=2)); check('icon frozen after missed day', icon() == ['Icon_frozen_7'], icon()); drawer('e-frozen')
    sh(f'am start -W -n {P}/.{icon()[0]}'); time.sleep(5); shot('f-frozen-app'); leave()
    clock(base + datetime.timedelta(days=3)); check('streak lost after second miss', icon() == ['Icon_zero_0'], icon())
    clock((base + datetime.timedelta(days=4)).replace(hour=17, minute=59, second=0)); put([dict(id='seed1', name='Read', color=1, days=[0,1,2,3,4,5,6], time='', created=day(-6), at=1, gone='', done={day(-i): 1 for i in range(-3, 7)})])
    sh(f'am start -W -n {P}/.MainActivity'); time.sleep(4); leave(); check('before 6 pm waits', icon() == ['Icon_wait_10'], icon())
    for _ in range(50):
        if icon() == ['Icon_late_10']: break
        time.sleep(15)
    check('6 pm change happens by itself', icon() == ['Icon_late_10'], f"{icon()} {sh('date').strip()}")
    widget(base)
    crash = subprocess.run(['adb', 'logcat', '-d', '-s', 'AndroidRuntime:E', 'chromium:E'], capture_output=True, text=True).stdout
    open(OUT + '/logcat.txt', 'w').write(crash); check('no crashes', 'FATAL EXCEPTION' not in crash or P not in crash)
try: only_widget() if 'widget' in sys.argv else main()
except Exception as e: say('ERROR', repr(e)); bad.append('error'); shot('error')
say('RESULT', 'FAILED: ' + ', '.join(bad) if bad else 'ALL PASSED'); sys.stdout.flush(); sys.exit(bool(bad))
