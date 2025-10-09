
```
import tkinter as tk
from tkinter import simpledialog, messagebox, Listbox, END
import threading
import os
import pyautogui
import webbrowser
import json
import pyttsx3
import speech_recognition as sr
import time
import datetime
from chatterbot import ChatBot
from chatterbot.trainers import ChatterBotCorpusTrainer
from PIL import Image, ImageTk   # ✅ إضافة مكتبة الصور الجديدة

# --- إعدادات أساسية ---
DEFAULT_LANGUAGE = 'ar-SA'

# --- إعداد الذكاء الاصطناعي المحلي (ChatterBot) ---
try:
    chatbot = ChatBot("LocalBot")
    trainer = ChatterBotCorpusTrainer(chatbot)
except Exception as e:
    print(f"خطأ في إعداد ChatterBot: {e}")
    def ask_ai_local(prompt):
        return "عفواً، الذكاء الاصطناعي غير متاح حالياً."
else:
    def ask_ai_local(prompt):
        try:
            response = chatbot.get_response(prompt)
            return str(response)
        except Exception as e:
            return "عفواً، حدث خطأ أثناء محاولة الرد."

# --- إعداد محرك الصوت ---
engine = pyttsx3.init()
def speak(text):
    engine.say(text)
    engine.runAndWait()

# --- إعداد التعرف على الصوت ---
recognizer = sr.Recognizer()
microphone = sr.Microphone()

# --- ملف حفظ الأوامر ---
COMMANDS_FILE = 'custom_commands.json'
def load_commands():
    try:
        with open(COMMANDS_FILE, 'r', encoding='utf-8') as f: return json.load(f)
    except FileNotFoundError: return {"ar-SA": {}, "ar-EG": {}, "en-US": {}}
def save_commands(commands):
    with open(COMMANDS_FILE, 'w', encoding='utf-8') as f: json.dump(commands, f, ensure_ascii=False, indent=4)
commands_dict = load_commands()

# --- متغيرات الخيوط ---
listener_thread = None
stop_listening = threading.Event()

# --- دالة تنفيذ الإجراءات ---
def execute_action(action, status_var):
    action_type = action.get('type')
    try:
        if action_type == 'open_app':
            os.startfile(action['path'])
            speak("تم فتح البرنامج")
        elif action_type == 'write_text':
            text = action['text']
            if "{{time}}" in text: text = text.replace("{{time}}", datetime.datetime.now().strftime("%H:%M:%S"))
            if "{{date}}" in text: text = text.replace("{{date}}", datetime.datetime.now().strftime("%Y-%m-%d"))
            pyautogui.write(text, interval=0.05)
            speak("تمت الكتابة")
        elif action_type == 'open_url':
            webbrowser.open(action['url'])
            speak("جاري فتح الرابط")
        elif action_type == 'click':
            pyautogui.click()
            speak("تم تنفيذ النقر")
        elif action_type == 'volume_up':
            for _ in range(3): pyautogui.press("volumeup")
            speak("تم رفع الصوت")
        elif action_type == 'volume_down':
            for _ in range(3): pyautogui.press("volumedown")
            speak("تم خفض الصوت")
        elif action_type == 'mute':
            pyautogui.press("volumemute")
            speak("تم كتم الصوت")
    except Exception as e:
        status_var.set(f"خطأ في التنفيذ: {str(e)}")

# --- الشاشة الرئيسية (لوحة التحكم) ---
def main_dashboard():
    root = tk.Tk()
    root.title("نظام التحكم الصوتي الذكي مشروع راويه سجا محمددي")
    root.geometry("700x550")

    status_var = tk.StringVar(value="حالة النظام: جاهز")
    language_var = tk.StringVar(value=DEFAULT_LANGUAGE)

    # ✅ إضافة صورة المايكروفون
    try:
        mic_image = Image.open("mic.png")   # لازم تكون الصورة في نفس مجلد الكود
        mic_image = mic_image.resize((120, 120))
        mic_photo = ImageTk.PhotoImage(mic_image)
        mic_label = tk.Label(root, image=mic_photo, bg="white")
        mic_label.pack(pady=10)
    except Exception as e:
        mic_label = tk.Label(root, text="🎤", font=("Arial", 50))  # لو ما لقى الصورة
        mic_label.pack(pady=10)

    tk.Label(root, textvariable=status_var, font=("Arial", 14), fg="blue").pack(pady=10)
    tk.Label(root, text="اختر اللغة:", font=("Arial", 12)).pack()

    commands_listbox = Listbox(root, width=70, height=12, font=("Arial", 10))
    commands_listbox.pack(pady=10, padx=10)

    def update_commands_list():
        commands_listbox.delete(0, END)
        lang = language_var.get()
        for trigger, action_info in commands_dict.get(lang, {}).items():
            commands_listbox.insert(END, f"الأمر: '{trigger}' -> الإجراء: {action_info['type']}")

    def add_new_command():
        lang = language_var.get()
        trigger = simpledialog.askstring("أمر جديد", "اكتب نص الأمر الصوتي:")
        if not trigger: return
        action_type_str = simpledialog.askstring("نوع الإجراء", "اختر: فتح برنامج / كتابة / فتح رابط / انقر / رفع الصوت / خفض الصوت / كتم الصوت")
        if not action_type_str: return
        action_type = action_type_str.lower()
        action_info = None
        if 'فتح برنامج' in action_type:
            path = simpledialog.askstring("مسار البرنامج", "ضع مسار البرنامج الكامل:")
            if path: action_info = {'type': 'open_app', 'path': path}
        elif 'كتابة' in action_type:
            text = simpledialog.askstring("نص للكتابة", "ما هو النص الذي تريد كتابته؟")
            if text: action_info = {'type': 'write_text', 'text': text}
        elif 'فتح رابط' in action_type:
            url = simpledialog.askstring("رابط", "ضع الرابط:")
            if url: action_info = {'type': 'open_url', 'url': url}
        elif 'انقر' in action_type: action_info = {'type': 'click'}
        elif 'رفع الصوت' in action_type: action_info = {'type': 'volume_up'}
        elif 'خفض الصوت' in action_type: action_info = {'type': 'volume_down'}
        elif 'كتم الصوت' in action_type: action_info = {'type': 'mute'}
        else: messagebox.showerror("خطأ", "نوع الإجراء غير مدعوم"); return
        if action_info:
            if lang not in commands_dict: commands_dict[lang] = {}
            commands_dict[lang][trigger.lower()] = action_info
            save_commands(commands_dict)
            update_commands_list()
            messagebox.showinfo("نجاح", f"تم حفظ الأمر '{trigger}' بنجاح!")

    tk.OptionMenu(root, language_var, "ar-SA", "ar-EG", "en-US").pack(pady=5)
    tk.Button(root, text="إضافة أمر جديد", font=("Arial", 12), command=add_new_command).pack(pady=10)

    # ✅ وميض المايكروفون أثناء الاستماع
    def blink_mic():
        if mic_label.winfo_viewable():
            mic_label.pack_forget()
        else:
            mic_label.pack(pady=10)
        if not stop_listening.is_set():
            root.after(600, blink_mic)

    def restart_listener(*args):
        global listener_thread
        if listener_thread and listener_thread.is_alive():
            stop_listening.set()
            listener_thread.join()
        stop_listening.clear()
        lang = language_var.get()
        update_commands_list()
        listener_thread = threading.Thread(target=listen_and_execute, args=(lang, status_var, stop_listening))
        listener_thread.daemon = True
        listener_thread.start()
        root.after(0, blink_mic)  # ✅ تشغيل الوميض أول ما يبدأ الاستماع

    def on_closing():
        stop_listening.set()
        if listener_thread and listener_thread.is_alive(): listener_thread.join()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    language_var.trace("w", restart_listener)
    restart_listener()
    root.mainloop()

# --- دالة الاستماع وتنفيذ الأوامر ---
def listen_and_execute(language, status_var, stop_event):
    while not stop_event.is_set():
        try:
            with microphone as source:
                status_var.set(f"اللغة: {language} | استمع الآن...")
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
            if stop_event.is_set(): break
            status_var.set("جاري معالجة الأمر...")
            command_text = recognizer.recognize_google(audio, language=language).lower()
            status_var.set(f"تم سماع: {command_text}")
            if command_text in commands_dict.get(language, {}):
                execute_action(commands_dict[language][command_text], status_var)
            else:
                status_var.set(f"أمر '{command_text}' غير موجود. سؤال الذكاء الاصطناعي...")
                ai_reply = ask_ai_local(command_text)
                pyautogui.write(ai_reply, interval=0.05)
                speak(ai_reply)
        except sr.WaitTimeoutError: continue
        except sr.UnknownValueError: status_var.set("لم أفهم الصوت، حاول مرة أخرى")
        except Exception as e: status_var.set(f"خطأ عام: {e}")

# --- شاشة تسجيل الدخول ---
def login_screen():
    CORRECT_USERNAME = "راوية سجا محمد"
    CORRECT_PASSWORD = "304430"
    def check_login():
        if username_entry.get() == CORRECT_USERNAME and password_entry.get() == CORRECT_PASSWORD:
            login_window.destroy()
            main_dashboard()
        else:
            error_label.config(text="اسم المستخدم أو كلمة المرور غير صحيحة")
            password_entry.delete(0, tk.END)
    login_window = tk.Tk()
    login_window.title("نظام التحكم الصوتي - تسجيل الدخول")
    login_window.geometry("400x300")
    tk.Label(login_window, text="اسم المستخدم:", font=("Arial", 14)).pack(pady=(20, 5))
    username_entry = tk.Entry(login_window, font=("Arial", 12), width=30)
    username_entry.pack(pady=5, padx=20)
    tk.Label(login_window, text="كلمة المرور:", font=("Arial", 14)).pack(pady=5)
    password_entry = tk.Entry(login_window, show="*", font=("Arial", 12), width=30)
    password_entry.pack(pady=5, padx=20)
    tk.Button(login_window, text="دخول", font=("Arial", 12), width=10, command=check_login).pack(pady=20)
    error_label = tk.Label(login_window, text="", font=("Arial", 10), fg="red")
    error_label.pack()
    login_window.mainloop()

# --- نقطة انطلاق البرنامج ---
if __name__ == "__main__":
    login_screen()

