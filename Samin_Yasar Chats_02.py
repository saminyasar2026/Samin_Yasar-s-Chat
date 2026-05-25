from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.clock import Clock
from kivy.animation import Animation
from datetime import datetime

import pyrebase
from cryptography.fernet import Fernet

# =========================
APP_NAME = "SAMIN_YASAR'S CHAT"
# =========================

firebaseConfig = {
    "apiKey": "YOUR_KEY",
    "authDomain": "YOUR_PROJECT",
    "databaseURL": "YOUR_DB",
    "storageBucket": "YOUR_BUCKET"
}

firebase = pyrebase.initialize_app(firebaseConfig)
db = firebase.database()
auth = firebase.auth()

current_user = ""
current_chat = ""

# =========================
# ENCRYPTION
# =========================
key = Fernet.generate_key()
cipher = Fernet(key)

def enc(m): return cipher.encrypt(m.encode()).decode()

def dec(m):
    try:
        return cipher.decrypt(m.encode()).decode()
    except:
        return m

# =========================
def anti_spam(msg):
    bad = ["free", "http", "click", "win", "money"]
    return not any(w in msg.lower() for w in bad) and len(msg) < 400

# =========================
# LOGIN
# =========================
class LoginScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)

        box = BoxLayout(orientation='vertical')

        self.u = TextInput(hint_text="Email", multiline=False)
        self.p = TextInput(hint_text="Password", password=True)

        btn = Button(text="LOGIN")
        btn.bind(on_press=self.login)

        box.add_widget(Label(text=APP_NAME))
        box.add_widget(self.u)
        box.add_widget(self.p)
        box.add_widget(btn)

        self.add_widget(box)

    def login(self, x):
        global current_user

        try:
            auth.sign_in_with_email_and_password(self.u.text, self.p.text)
        except:
            auth.create_user_with_email_and_password(self.u.text, self.p.text)

        current_user = self.u.text

        db.child("users").child(current_user).set({
            "online": True,
            "last_seen": str(datetime.now())
        })

        self.manager.current = "chatlist"

# =========================
# CHAT LIST
# =========================
class ChatList(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)

        self.box = BoxLayout(orientation='vertical')
        root = BoxLayout(orientation='vertical')

        root.add_widget(Label(text="USERS"))
        root.add_widget(self.box)

        self.add_widget(root)

        Clock.schedule_interval(self.refresh, 3)

    def refresh(self, dt):
        if self.manager.current == "chatlist":
            self.load_users()

    def on_enter(self):
        self.load_users()

    def load_users(self):
        self.box.clear_widgets()

        try:
            users = db.child("users").get().val() or {}
        except:
            users = {}

        for u in users:
            if u != current_user:

                status = "🟢" if users[u].get("online") else "⚪"

                btn = Button(text=f"{status} {u}", opacity=0)
                btn.bind(on_press=self.open_chat)

                Animation(opacity=1, d=0.2).start(btn)
                self.box.add_widget(btn)

    def open_chat(self, btn):
        global current_chat
        current_chat = btn.text.replace("🟢 ", "").replace("⚪ ", "")
        self.manager.current = "chat"

# =========================
# CHAT SCREEN (MOBILE FIXED)
# =========================
class ChatScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)

        self.root = BoxLayout(orientation='vertical')

        self.title = Label(text=APP_NAME, size_hint=(1, 0.1))

        # scrollable chat FIX
        self.chat_label = Label(size_hint_y=None, markup=True)
        self.chat_label.bind(texture_size=self.update_height)

        self.scroll = ScrollView(size_hint=(1, 0.6))
        self.scroll.add_widget(self.chat_label)

        self.typing = Label(size_hint=(1, 0.05))

        self.msg = TextInput(size_hint=(1, 0.1))

        send = Button(text="SEND", size_hint=(1, 0.1))
        send.bind(on_press=self.send_msg)

        self.root.add_widget(self.title)
        self.root.add_widget(self.scroll)
        self.root.add_widget(self.typing)
        self.root.add_widget(self.msg)
        self.root.add_widget(send)

        self.add_widget(self.root)

        Clock.schedule_interval(self.load, 1.5)

    def update_height(self, instance, value):
        instance.height = instance.texture_size[1]
        self.scroll.scroll_y = 0

    # SEND
    def send_msg(self, x):
        if self.msg.text.strip() and anti_spam(self.msg.text):

            chat_id = "_".join(sorted([current_user, current_chat]))

            db.child("messages").child(chat_id).push({
                "sender": current_user,
                "msg": enc(self.msg.text),
                "time": str(datetime.now()),
                "seen": False
            })

            self.msg.text = ""

    # LOAD CHAT SAFE
    def load(self, dt):

        if not current_user or not current_chat:
            return

        chat_id = "_".join(sorted([current_user, current_chat]))

        try:
            data = db.child("messages").child(chat_id).get().val() or {}
        except:
            data = {}

        out = []

        for k, m in data.items():

            text = dec(m.get("msg", ""))
            sender = m.get("sender", "user")
            seen = "✓✓" if m.get("seen") else "✓"

            out.append(f"[b]{sender}[/b] {seen}: {text}")

        self.chat_label.text = "\n".join(out[-40:])

        # typing SAFE
        try:
            t = db.child("typing").child(current_chat).get().val()
            self.typing.text = f"⌨ {t['user']} typing..." if t else ""
        except:
            self.typing.text = ""

# =========================
class WhatsProMax(App):
    def build(self):
        sm = ScreenManager()
        sm.add_widget(LoginScreen(name="login"))
        sm.add_widget(ChatList(name="chatlist"))
        sm.add_widget(ChatScreen(name="chat"))
        return sm

WhatsProMax().run()