# Chay hang doi dang YouTube Viet An (dung cho nhiem vu hang ngay, khong can may tinh anh Vuong)
# python3 chay-hang-doi.py [so_toi_da=6]
# - Doc hang-doi.json (thu tu da duyet) va so-da-dang.json tren main
# - Lay toi da N video chua dang, gio hen con cach hien tai >= 90 phut, nhanh cho/<tag> con ton tai
# - Kich hoat dang.yml tung video mot, cho xong roi moi sang video sau; gap loi quota thi dung
# - In bao cao ngan: da len lich, loi, tre gio, con lai
import json, subprocess, sys, time, base64, datetime
R = 'vohoaphuc85-eng/vietan-yt'
N = int(sys.argv[1]) if len(sys.argv) > 1 else 6
def gh(*a):
    return subprocess.run(['gh', 'api', *a], check=True, text=True, capture_output=True).stdout
def doc(path):
    return json.loads(base64.b64decode(gh(f'repos/{R}/contents/{path}', '-q', '.content')).decode())
hang = doc('hang-doi.json'); so = doc('so-da-dang.json')
nhanh = set()
page = 1
while True:
    b = json.loads(gh(f'repos/{R}/branches?per_page=100&page={page}'))
    nhanh |= {x['name'] for x in b}
    if len(b) < 100: break
    page += 1
bay_gio = datetime.datetime.utcnow() + datetime.timedelta(hours=7)
cho, tre, thieu = [], [], []
for h in hang:
    if h['tag'] in so: continue
    hen = datetime.datetime.fromisoformat(h['hen'])
    if hen < bay_gio + datetime.timedelta(minutes=90): tre.append(h); continue
    if f"cho/{h['tag']}" not in nhanh: thieu.append(h); continue
    cho.append(h)
xong, loi = [], []
for h in cho[:N]:
    tag = h['tag']
    before = gh(f'repos/{R}/actions/workflows/dang.yml/runs?per_page=1', '-q', '.workflow_runs[0].id').strip()
    gh('-X', 'POST', f'repos/{R}/actions/workflows/dang.yml/dispatches', '-f', 'ref=main', '-f', f'inputs[tag]={tag}')
    rid = before
    for _ in range(36):
        time.sleep(5)
        rid = gh(f'repos/{R}/actions/workflows/dang.yml/runs?per_page=1', '-q', '.workflow_runs[0].id').strip()
        if rid != before: break
    for _ in range(90):
        if gh(f'repos/{R}/actions/runs/{rid}', '-q', '.status').strip() == 'completed': break
        time.sleep(10)
    concl = gh(f'repos/{R}/actions/runs/{rid}', '-q', '.conclusion').strip()
    job = gh(f'repos/{R}/actions/runs/{rid}/jobs', '-q', '.jobs[0].id').strip()
    log = gh(f'repos/{R}/actions/jobs/{job}/logs')
    dong = [l.split('Z ', 1)[-1] for l in log.splitlines() if any(k in l for k in ('ĐÃ ĐĂNG', '::error', 'quota', 'Error', 'exceeded'))]
    if concl == 'success':
        link = next((l.split('ĐÃ ĐĂNG ')[1].split()[0] for l in dong if 'ĐÃ ĐĂNG' in l), '?')
        xong.append((tag, h['hen'], h.get('tieu_de', ''), link))
    else:
        loi.append((tag, h['hen'], ' | '.join(dong)[:300]))
        if any(k in ' '.join(dong).lower() for k in ('quota', 'exceeded', 'uploadlimit')): break
con = len(cho) - len(xong)
print(f'=== {bay_gio:%d/%m/%Y %H:%M} (giờ VN) ===')
print(f'Đã lên lịch hôm nay: {len(xong)}')
for t in xong: print('  ✔', t[1].replace('T', ' '), t[3], t[2])
if loi:
    print(f'Lỗi: {len(loi)}')
    for t in loi: print('  ✘', t[1], t[0], t[2])
if tre:
    print(f'Trễ giờ hẹn, chưa đăng (cần anh Vương quyết dời ngày): {len(tre)}')
    for t in tre: print('  !', t['hen'], t['tag'], t.get('tieu_de', ''))
if thieu:
    print(f'Thiếu nhánh video (chưa nạp): {len(thieu)}')
    for t in thieu: print('  ?', t['hen'], t['tag'])
print(f'Còn chờ trong hàng đợi: {con}')
nxt = [h for h in cho[len(xong) + len(loi):]][:1]
if nxt: print('Video kế tiếp:', nxt[0]['hen'], nxt[0].get('tieu_de', ''))
