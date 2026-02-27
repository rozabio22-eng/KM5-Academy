import os, json, uuid
from flask import Flask, render_template_string, request, redirect, url_for, session
from datetime import datetime

app = Flask(__name__)
app.secret_key = "km5_fortress_v11_final"

# --- إعدادات قاعدة البيانات والمجلدات ---
BASE_DIR = os.getcwd()
DB_FILE = os.path.join(BASE_DIR, 'database.json')
UPLOAD_DIR = os.path.join(BASE_DIR, 'static', 'videos')
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_DIR

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"students": [], "archive": [], "is_live": False, "live_url": "", "watch_logs": []}

def save_db(data):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

db = load_db()

def gen_code():
    import random, string
    return "KM5-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

# --- التصميم الاحترافي (CSS) ---
STYLE = '''
<style>
    :root { --bg: #0d1117; --card: #161b22; --primary: #58a6ff; --accent: #f85149; --text: #c9d1d9; --success: #238636; }
    body { background: var(--bg); color: var(--text); font-family: 'Segoe UI', sans-serif; margin: 0; direction: rtl; user-select: none; }
    .container { max-width: 900px; margin: auto; padding: 20px; }
    .glass-card { background: var(--card); border: 1px solid #30363d; border-radius: 12px; padding: 20px; margin-bottom: 20px; box-shadow: 0 4px 10px rgba(0,0,0,0.5); }
    .btn { padding: 10px 20px; border-radius: 8px; border: none; cursor: pointer; font-weight: bold; color: white; text-decoration: none; display: inline-flex; align-items: center; justify-content: center; transition: 0.3s; }
    .btn-primary { background: var(--primary); }
    .btn-danger { background: var(--accent); }
    .btn-sm { padding: 5px 10px; font-size: 11px; }
    input { background: #010409; border: 1px solid #30363d; color: white; padding: 12px; border-radius: 6px; width: 100%; margin: 10px 0; box-sizing: border-box; }
    .live-banner { background: #7e1212; color: white; padding: 15px; text-align: center; border-radius: 12px; margin-bottom: 20px; animation: pulse 1.5s infinite; border: 1px solid #ff1744; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.7; } }
    .watermark { position: absolute; color: rgba(88, 166, 255, 0.25); font-size: 14px; font-weight: bold; pointer-events: none; z-index: 9999; text-shadow: 0px 0px 2px rgba(0,0,0,0.5); white-space: nowrap; }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; }
    td, th { padding: 12px; border-bottom: 1px solid #333; text-align: center; }
</style>
'''

# --- صفحات تسجيل الدخول ---
@app.route('/')
def home():
    return render_template_string(STYLE + '''
    <div style="height:100vh; display:flex; align-items:center; justify-content:center;">
        <div class="glass-card" style="width:340px; text-align:center; border-bottom: 4px solid var(--primary);">
            <h1 style="color:var(--primary); margin:0;">KM5 ACADEMY</h1>
            <p style="color:gray; font-size:12px;">منصة التعليم الآمنة</p>
            <form action="/auth" method="post">
                <input type="text" name="code" placeholder="أدخل كود الدخول الخاص بك" required>
                <button type="submit" class="btn btn-primary" style="width:100%; margin-top:10px;">دخول الطالب</button>
            </form>
        </div>
    </div>
    ''')

@app.route('/auth', methods=['POST'])
def auth():
    global db
    code = request.form.get('code')
    if code == "beno20035": return redirect('/admin')
    if code == "kemookm21iq": return redirect('/teacher')
    
    db = load_db()
    student = next((s for s in db["students"] if s['code'] == code), None)
    if student:
        if student['current_session_id']: return "<body style='background:#000; color:red; text-align:center;'><h2>⚠️ الكود مفتوح حالياً في جهاز آخر!</h2></body>"
        token = str(uuid.uuid4())
        student['current_session_id'] = token
        save_db(db)
        session['user_token'] = token
        session['user_code'] = code
        return redirect(f'/student/{code}')
    return "الكود غير صحيح، راجع المدير مرتضى."

# --- واجهة الطالب ---
@app.route('/student/<code>')
def student(code):
    db = load_db()
    student = next((s for s in db["students"] if s['code'] == code), None)
    if not student or session.get('user_token') != student['current_session_id']: return redirect('/')
    
    current_vid = session.get('current_vid', db["archive"][-1]['url'] if db["archive"] else "")
    return render_template_string(STYLE + '''
    <div class="container">
        {% if is_live %}<div class="live-banner"><b>🔴 بث مباشر نشط حالياً</b><br><a href="{{ live_url }}" target="_blank" class="btn btn-primary" style="background:white; color:red; margin-top:8px;">انضم الآن</a></div>{% endif %}
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <h3>أهلاً، {{ name }}</h3>
            <a href="/logout/{{ code }}" style="color:var(--accent); text-decoration:none; font-size:12px;">تسجيل خروج</a>
        </div>
        <div style="position:relative; background:#000; border-radius:12px; overflow:hidden; border: 2px solid #30363d;">
            <div id="wm1" class="watermark">{{ name }} | {{ code }}</div>
            <div id="wm2" class="watermark">{{ name }} | {{ code }}</div>
            <video width="100%" controls controlsList="nodownload" oncontextmenu="return false;"><source src="{{ vid }}" type="video/mp4"></video>
        </div>
        <div class="glass-card" style="margin-top:20px;">
            <h4>أرشيف الدروس</h4>
            {% for item in archive|reverse %}
            <div style="display:flex; justify-content:space-between; padding:12px; border-bottom:1px solid #333;">
                <span>{{ item.title }}</span><a href="/v/{{ item.id }}/{{ code }}" style="color:var(--primary); font-weight:bold;">مشاهدة</a>
            </div>
            {% endfor %}
        </div>
    </div>
    <script>
        function move(){
            const wm1 = document.getElementById('wm1'); const wm2 = document.getElementById('wm2');
            wm1.style.top = Math.random()*80+'%'; wm1.style.left = Math.random()*70+'%';
            wm2.style.top = Math.random()*80+'%'; wm2.style.left = Math.random()*70+'%';
        }
        setInterval(move, 4000); move();
        document.addEventListener('keydown', (e) => { if(e.key === 'PrintScreen') { alert('التصوير ممنوع!'); e.preventDefault(); } });
    </script>
    ''', name=student['name'], code=student['code'], archive=db["archive"], vid=current_vid, is_live=db["is_live"], live_url=db["live_url"])

# --- لوحة المدير مرتضى (صلاحيات كاملة + حذف) ---
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    global db
    db = load_db()
    if request.method == 'POST':
        name = request.form.get('name')
        if len(db["students"]) < 11:
            db["students"].append({"name": name, "code": gen_code(), "current_session_id": None})
            save_db(db)
        return redirect('/admin')
    
    return render_template_string(STYLE + '''
    <div class="container">
        <h2>🛡️ لوحة المدير مرتضى</h2>
        <div style="display:grid; grid-template-columns: 1fr 1fr; gap:20px;">
            <div>
                <div class="glass-card">
                    <h4>إضافة طالب ({{ students|length }}/11)</h4>
                    <form method="post"><input type="text" name="name" placeholder="اسم الطالب الكامل" required><button class="btn btn-primary" style="width:100%;">توليد الكود</button></form>
                </div>
                <div class="glass-card">
                    <h4>إدارة المحتوى (حذف)</h4>
                    {% for v in archive %}
                    <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:8px;">
                        <span>{{ v.title }}</span><a href="/delete_video/{{ v.id }}" style="color:red;">حذف</a>
                    </div>
                    {% endfor %}
                </div>
            </div>
            <div class="glass-card">
                <h4>المشتركين</h4>
                <table>
                    {% for s in students %}
                    <tr>
                        <td>{{ s.name }}</td>
                        <td><button class="btn btn-sm btn-primary" onclick="navigator.clipboard.writeText('{{ s.code }}'); alert('تم نسخ الكود')">نسخ</button></td>
                        <td><a href="/delete_student/{{ s.code }}" style="color:red; font-size:11px;">حذف</a></td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
        </div>
        <div class="glass-card" style="max-height:150px; overflow-y:auto;">
            <h4>🔔 سجل النشاط</h4>
            {% for log in logs %}<div style="font-size:11px; border-bottom:1px solid #333; padding:4px;">{{ log.time }} - {{ log.msg }}</div>{% endfor %}
        </div>
    </div>
    ''', students=db["students"], archive=db["archive"], logs=db["watch_logs"])

# --- واجهة كمال الأستاذ (رفع فقط) ---
@app.route('/teacher', methods=['GET', 'POST'])
def teacher():
    global db
    db = load_db()
    if request.method == 'POST':
        if 'video_file' in request.files:
            file = request.files['video_file']
            title = request.form.get('title')
            if file and title:
                fn = f"{datetime.now().timestamp()}.mp4"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], fn))
                db["archive"].append({"id": len(db["archive"]), "title": title, "url": f"/static/videos/{fn}", "filename": fn})
        if 'live_url' in request.form:
            db["is_live"] = True
            db["live_url"] = request.form.get('live_url')
        if 'stop_live' in request.form: db["is_live"] = False
        save_db(db)
        return redirect('/teacher')
    
    return render_template_string(STYLE + '''
    <div class="container">
        <h2>👨‍🏫 واجهة الأستاذ كمال</h2>
        <div class="glass-card">
            <h4>🔴 التحكم بالبث المباشر</h4>
            <form method="post"><input type="text" name="live_url" placeholder="رابط البث"><button class="btn btn-danger" style="width:100%;">بدء البث</button></form>
            <form method="post" style="margin-top:5px;"><input type="hidden" name="stop_live" value="1"><button class="btn" style="background:#444; width:100%;">إيقاف البث</button></form>
        </div>
        <div class="glass-card">
            <h4>📤 رفع فيديو جديد</h4>
            <form method="post" enctype="multipart/form-data">
                <input type="text" name="title" placeholder="عنوان الدرس" required>
                <input type="file" name="video_file" required>
                <button class="btn btn-primary" style="width:100%;">نشر المحاضرة</button>
            </form>
        </div>
    </div>
    ''')

# --- العمليات الخلفية (حذف وتصفير) ---
@app.route('/delete_student/<code>')
def delete_student(code):
    global db
    db = load_db(); db["students"] = [s for s in db["students"] if s['code'] != code]
    save_db(db); return redirect('/admin')

@app.route('/delete_video/<int:vid_id>')
def delete_video(vid_id):
    global db
    db = load_db()
    video = next((v for v in db["archive"] if v['id'] == vid_id), None)
    if video:
        try: os.remove(os.path.join(app.config['UPLOAD_FOLDER'], video['filename']))
        except: pass
        db["archive"] = [v for v in db["archive"] if v['id'] != vid_id]
        save_db(db)
    return redirect('/admin')

@app.route('/v/<int:vid_id>/<code>')
def set_vid(vid_id, code):
    global db
    db = load_db()
    s = next((x for x in db["students"] if x['code'] == code), None)
    v = next((x for x in db["archive"] if x['id'] == vid_id), None)
    if v and s:
        session['current_vid'] = v['url']
        db["watch_logs"].insert(0, {"msg": f"الطالب {s['name']} فتح {v['title']}", "time": datetime.now().strftime("%H:%M")})
        save_db(db)
    return redirect(f'/student/{code}')

@app.route('/logout/<code>')
def logout(code):
    global db
    db = load_db()
    for s in db["students"]:
        if s['code'] == code: s['current_session_id'] = None
    save_db(db); session.clear(); return redirect('/')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
