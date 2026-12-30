import sys, os, json, math, random, threading, base64, time, urllib.request
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

BASE = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
def path(*p): return os.path.join(BASE, *p)
RES = getattr(sys, "_MEIPASS", BASE)   # файлы, зашитые внутрь exe
CFG = dict(sound=True, volume=60, size=220, crawl=True, model="gemma3:4b", sd="http://127.0.0.1:7860")
try: CFG.update(json.load(open(path("settings.json"), encoding="utf-8")))
except Exception: pass
def save():
    try: json.dump(CFG, open(path("settings.json"), "w", encoding="utf-8"))
    except OSError: pass
def post(url, data):
    q = urllib.request.Request(url, json.dumps(data).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(q, timeout=600))

class Pet(QWidget):
    def __init__(s):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        s.setAttribute(Qt.WA_TranslucentBackground)
        s.img = {n: QPixmap(os.path.join(RES, n + ".png")) for n in ("front", "left", "right")}
        s.look = "front"; s.q = [0.0, 0.0]; s.v = [0.0, 0.0]   # наклон и растяжение желе
        s.press = None; s.drag = False; s.vel = QPointF(); s.t = 0
        s.player = QMediaPlayer(); s.out = QAudioOutput(); s.player.setAudioOutput(s.out)
        s.resize_pet(); g = QApplication.primaryScreen().availableGeometry()
        s.pos_ = QPointF(g.center().x(), g.bottom() - s.height()); s.move(s.pos_.toPoint()); s.target = None; s.wait = 60
        s.chat = Chat(s)
        s.timer = QTimer(s); s.timer.timeout.connect(s.tick); s.timer.start(16)
        QTimer.singleShot(5000, s.random_sound)

    def resize_pet(s):
        s.setFixedSize(int(CFG["size"] * 1.8), int(CFG["size"] * 1.6))

    def sound(s):
        f = []   # сначала папка sounds рядом с exe, иначе звуки из самого exe
        for d in (path("sounds"), os.path.join(RES, "sounds")):
            if os.path.isdir(d):
                f = [os.path.join(d, x) for x in os.listdir(d) if x.lower().endswith((".mp3", ".wav", ".ogg", ".m4a"))]
            if f: break
        if CFG["sound"] and f and s.player.playbackState() != QMediaPlayer.PlayingState:
            s.out.setVolume(CFG["volume"] / 100)
            s.player.setSource(QUrl.fromLocalFile(random.choice(f))); s.player.play()

    def random_sound(s):
        s.sound(); QTimer.singleShot(random.randint(15000, 60000), s.random_sound)

    def kick(s, x, y):
        s.v[0] += x; s.v[1] += y

    def tick(s):
        s.t += 1
        if not s.drag and CFG["crawl"] and not s.chat.isVisible():
            if s.target is None:
                s.wait -= 1; s.look = "front"
                if s.wait <= 0:
                    g = QApplication.primaryScreen().availableGeometry()
                    s.target = QPointF(random.uniform(g.left(), g.right() - s.width()), random.uniform(g.top(), g.bottom() - s.height()))
                elif random.random() < 0.008: s.kick(random.uniform(-.05, .05), .08)
            else:
                d = s.target - s.pos_; n = math.hypot(d.x(), d.y())
                if n < 4: s.target = None; s.wait = random.randint(60, 300); s.kick(0, -.06)
                else:
                    step = 1.6 * max(0, math.sin(s.t * .12)) + .2   # ползёт рывками
                    s.pos_ += d / n * step; s.move(s.pos_.toPoint())
                    s.look = "right" if d.x() > 0 else "left"; s.kick(0, math.sin(s.t * .12) * .004)
        for i in (0, 1):
            s.v[i] = (s.v[i] - s.q[i] * .045) * .93
            s.q[i] = max(-.45, min(.45, s.q[i] + s.v[i]))
        s.update()

    def paintEvent(s, _):
        p = QPainter(s); p.setRenderHint(QPainter.SmoothPixmapTransform)
        pm = s.img[s.look]; size = CFG["size"]; k = pm.height() / 48
        h = size * (1 + s.q[1] + .02 * math.sin(s.t * .05)); w = size * (1 - s.q[1] * .6)
        floor = s.height() - size * .12
        for i in range(48):
            u = 1 - (i + .5) / 48                       # 1 = макушка, 0 = низ
            dx = s.q[0] * size * u * u + math.sin(s.t * .09 + i * .2) * abs(s.q[0]) * 8
            y = floor - h * .92 + h * i / 48
            p.drawPixmap(QRectF((s.width() - w) / 2 + dx, y, w, h / 48 + 1), pm, QRectF(0, i * k, pm.width(), k))

    def mousePressEvent(s, e):
        if e.button() == Qt.LeftButton:
            s.press = s.last = e.globalPosition(); s.offset = s.press - QPointF(s.pos()); s.since = time.time(); s.kick(0, -.07)

    def mouseMoveEvent(s, e):
        if s.press is None: return
        g = e.globalPosition(); m = g - s.press
        if not s.drag and (math.hypot(m.x(), m.y()) > 6 or time.time() - s.since > .3):
            s.drag = True; s.target = None; s.look = "front"; s.sound()
        if s.drag:
            d = g - s.last; a = d - s.vel; s.vel = d; s.last = g
            s.kick(-a.x() * .0025, a.y() * .0025)
            s.pos_ = g - s.offset; s.move(s.pos_.toPoint())

    def mouseReleaseEvent(s, e):
        if e.button() != Qt.LeftButton or s.press is None: return
        if not s.drag:
            s.sound(); s.chat.move(max(0, s.x() - 380), max(40, s.y() - 250)); s.chat.show(); s.chat.activateWindow()
        s.press = None; s.drag = False; s.vel = QPointF(); s.kick(0, -.1)

class Chat(QWidget):
    done = Signal(str, str)
    def __init__(s, pet):
        super().__init__(None, Qt.WindowStaysOnTopHint)
        s.pet = pet; s.history = []; s.setWindowTitle("SCP-999"); s.resize(380, 500)
        tabs = QTabWidget(); QVBoxLayout(s).addWidget(tabs)
        c = QWidget(); l = QVBoxLayout(c); s.log = QTextBrowser(); s.inp = QLineEdit(); s.inp.setPlaceholderText("Напиши что-нибудь…")
        a = QPushButton("Спросить"); b = QPushButton("Нарисовать"); row = QHBoxLayout(); row.addWidget(a); row.addWidget(b)
        for w in (s.log, s.inp): l.addWidget(w)
        l.addLayout(row); tabs.addTab(c, "Чат")
        a.clicked.connect(s.ask); s.inp.returnPressed.connect(s.ask); b.clicked.connect(s.draw); s.done.connect(s.show_answer)
        o = QWidget(); f = QFormLayout(o); tabs.addTab(o, "Настройки")
        def check(key, text):
            w = QCheckBox(text); w.setChecked(CFG[key]); w.toggled.connect(lambda v: s.set(key, v)); f.addRow(w)
        check("sound", "Звуки включены"); check("crawl", "Ползать по экрану")
        for key, text, lo, hi in (("volume", "Громкость", 0, 100), ("size", "Размер", 120, 350)):
            w = QSlider(Qt.Horizontal); w.setRange(lo, hi); w.setValue(CFG[key]); w.valueChanged.connect(lambda v, k=key: s.set(k, v)); f.addRow(text, w)
        for key, text in (("model", "Модель Ollama"), ("sd", "Адрес для картинок")):
            w = QLineEdit(CFG[key]); w.textChanged.connect(lambda v, k=key: s.set(k, v)); f.addRow(text, w)
        q = QPushButton("Закрыть SCP-999"); q.clicked.connect(QApplication.quit); f.addRow(q)

    def set(s, k, v):
        CFG[k] = v; save()
        if k == "size": s.pet.resize_pet()
        if k == "sound" and not v: s.pet.player.stop()
        if k == "volume": s.pet.out.setVolume(v / 100)

    def take(s):
        t = s.inp.text().strip(); s.inp.clear()
        if t: s.log.append("<b>Ты:</b> " + t.replace("<", "&lt;"))
        return t

    def ask(s):
        t = s.take()
        if not t: return
        s.history.append({"role": "user", "content": t}); msgs = s.history[-10:]
        def work():
            try:
                sys_ = {"role": "system", "content": "Ты SCP-999, добрый весёлый оранжевый слизень-помощник. Отвечай по-русски, коротко."}
                r = post("http://127.0.0.1:11434/api/chat", {"model": CFG["model"], "messages": [sys_] + msgs, "stream": False})
                s.done.emit("text", r["message"]["content"])
            except Exception as e: s.done.emit("err", f"Не достучался до Ollama. Запущена? Модель скачана? ({e})")
        threading.Thread(target=work, daemon=True).start()

    def draw(s):
        t = s.take()
        if not t: return
        s.log.append("<i>Рисую…</i>")
        def work():
            try:
                r = post(CFG["sd"].rstrip("/") + "/sdapi/v1/txt2img", {"prompt": t, "steps": 25, "width": 512, "height": 512})
                os.makedirs(path("pictures"), exist_ok=True); f = path("pictures", f"{int(time.time())}.png")
                open(f, "wb").write(base64.b64decode(r["images"][0])); s.done.emit("img", f)
            except Exception as e: s.done.emit("err", f"Не получилось. Запущен Forge с ключом --api? ({e})")
        threading.Thread(target=work, daemon=True).start()

    def show_answer(s, kind, x):
        if kind == "img":
            s.log.append(f'<img src="{QUrl.fromLocalFile(x).toString()}" width="320"><br>Сохранено: {x}')
        else:
            if kind == "text": s.history.append({"role": "assistant", "content": x})
            s.log.append("<b>999:</b> " + x.replace("<", "&lt;").replace("\n", "<br>"))
        s.pet.kick(0, .1); s.pet.sound()

app = QApplication(sys.argv); app.setQuitOnLastWindowClosed(False)
pet = Pet(); pet.show()
if "--test" in sys.argv:
    pet.kick(.1, .1); pet.chat.show(); QTimer.singleShot(1000, app.quit)
app.exec()
