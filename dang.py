# Đăng video lên kênh YouTube Việt An Express. Chạy trên máy GitHub (dang.yml).
#   python3 dang.py kiem      → chỉ kiểm tra kết nối
#   python3 dang.py tai       → đăng video trong thư mục tai/ theo tai/thong-tin.json
import json, os, sys, glob, time, datetime, urllib.request, urllib.parse
SO = 'so-da-dang.json'

def env(k): return ''.join(os.environ.get(k, '').split())   # bỏ khoảng trắng / xuống dòng lỡ dán

def token():
    d = urllib.parse.urlencode({'client_id': env('YT_CLIENT_ID'), 'client_secret': env('YT_CLIENT_SECRET'),
                                'refresh_token': env('YT_VIETAN_REFRESH'), 'grant_type': 'refresh_token'}).encode()
    return json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token', d, timeout=60))['access_token']

def api(tk, method, url, body=None, data=None, ct='application/json', hdr=None):
    h = {'Authorization': 'Bearer ' + tk, 'Content-Type': ct, **(hdr or {})}
    rq = urllib.request.Request(url, data=data if data is not None else (json.dumps(body).encode() if body is not None else None), method=method, headers=h)
    return urllib.request.urlopen(rq, timeout=1800)

def kiem():
    tk = token()
    r = json.load(api(tk, 'GET', 'https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true'))
    print('ket noi ok:', ', '.join(c['snippet']['title'] for c in r.get('items', [])) or '(không thấy kênh)')

def dang():
    tt = json.load(open('tai/thong-tin.json', encoding='utf-8'))
    tag = os.environ.get('TAG', '')
    so = json.load(open(SO, encoding='utf-8')) if os.path.exists(SO) else {}
    if tag in so: print('đã đăng rồi:', so[tag]); return
    vid = 'tai/' + tt['video']
    che = tt.get('che_do', 'private')                 # private | unlisted | public | lich
    st = {'privacyStatus': 'private' if che == 'lich' else che, 'selfDeclaredMadeForKids': False,
          'containsSyntheticMedia': bool(tt.get('co_ai', True))}   # khai báo có dùng AI (YouTube yêu cầu)
    if che == 'lich':                                  # giờ VN, vd "2026-12-10T07:00"
        t = datetime.datetime.fromisoformat(tt['hen_gio']) - datetime.timedelta(hours=7)
        st['publishAt'] = t.strftime('%Y-%m-%dT%H:%M:%S.000Z')
    meta = {'snippet': {'title': tt['tieu_de'][:100], 'description': tt.get('mo_ta', '')[:4900],
                        'tags': tt.get('the', [])[:30], 'categoryId': tt.get('danh_muc', '22'),
                        'defaultLanguage': 'vi', 'defaultAudioLanguage': 'vi'}, 'status': st}
    tk = token(); n = os.path.getsize(vid)
    r = api(tk, 'POST', 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
            body=meta, ct='application/json; charset=UTF-8',
            hdr={'X-Upload-Content-Length': str(n), 'X-Upload-Content-Type': 'video/*'})
    up = r.headers['Location']
    for lan in range(5):                               # thử lại khi mạng chập chờn
        try:
            with open(vid, 'rb') as f:
                kq = json.load(api(tk, 'PUT', up, data=f.read(), ct='video/*')); break
        except Exception as e:
            print('lỗi tải lên, thử lại', lan + 1, e, flush=True); time.sleep(20 * (lan + 1))
    else: sys.exit('::error::Không tải được video lên YouTube')
    vid_id = kq['id']; print('ĐÃ ĐĂNG https://youtu.be/' + vid_id, che, st.get('publishAt', ''), flush=True)
    if tt.get('bia') and os.path.exists('tai/' + tt['bia']):      # ảnh bìa (kênh cần xác minh số điện thoại)
        try:
            api(tk, 'POST', 'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=' + vid_id,
                data=open('tai/' + tt['bia'], 'rb').read(), ct='image/jpeg'); print('đã gắn ảnh bìa')
        except Exception as e: print('chưa gắn được ảnh bìa:', e)
    if tt.get('danh_sach'):                                         # ID danh sách phát (PL...)
        try:
            api(tk, 'POST', 'https://www.googleapis.com/youtube/v3/playlistItems?part=snippet',
                body={'snippet': {'playlistId': tt['danh_sach'], 'resourceId': {'kind': 'youtube#video', 'videoId': vid_id}}})
            print('đã thêm vào danh sách phát')
        except Exception as e: print('chưa thêm được vào danh sách phát:', e)
    so[tag] = {'id': vid_id, 'tieu_de': tt['tieu_de'], 'che_do': che, 'hen': tt.get('hen_gio', ''),
               'luc': datetime.datetime.utcnow().isoformat(timespec='minutes') + 'Z'}
    json.dump(so, open(SO, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    kiem() if sys.argv[1:] == ['kiem'] else dang()
