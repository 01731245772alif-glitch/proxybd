import tkinter as tk
from tkinter import ttk, messagebox
import threading, requests, subprocess, json, sys, os, time
from datetime import datetime

# ─── CONFIG: শুধু এই URL পরিবর্তন করুন ───────────────────
SERVER_URL = "https://your-railway-app.railway.app"
# ─────────────────────────────────────────────────────────

class ProxyBDApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ProxyBD — Premium Proxy")
        self.root.geometry("380x520")
        self.root.resizable(False, False)
        self.root.configure(bg="#0a0a0f")

        # State
        self.connected = False
        self.proxy_proc = None
        self.user_data = None
        self.mb_used = 0.0
        self.session_file = os.path.join(os.environ.get('APPDATA',''), 'proxybd_session.json')

        self._build_ui()
        self._load_saved_session()

    def _build_ui(self):
        root = self.root

        # Header
        hdr = tk.Frame(root, bg="#111118", pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr, text="PROXY", bg="#111118", fg="#00e5ff",
                 font=("Helvetica", 22, "bold")).pack(side="left", padx=(24,0))
        tk.Label(hdr, text="BD", bg="#111118", fg="#7c3aed",
                 font=("Helvetica", 22, "bold")).pack(side="left")
        tk.Label(hdr, text="Premium VPN Proxy", bg="#111118", fg="#64748b",
                 font=("Helvetica", 9)).pack(side="left", padx=8, pady=(8,0))

        # Login Frame
        self.login_frame = tk.Frame(root, bg="#0a0a0f", padx=30)
        self.login_frame.pack(fill="both", expand=True)
        self._build_login()

        # Main Frame (hidden initially)
        self.main_frame = tk.Frame(root, bg="#0a0a0f", padx=30)

    def _build_login(self):
        f = self.login_frame
        tk.Label(f, text="লগইন করুন", bg="#0a0a0f", fg="#e2e8f0",
                 font=("Helvetica", 13, "bold")).pack(pady=(24,16))

        tk.Label(f, text="USERNAME", bg="#0a0a0f", fg="#64748b",
                 font=("Helvetica", 8, "bold")).pack(anchor="w")
        self.username_var = tk.StringVar()
        tk.Entry(f, textvariable=self.username_var, bg="#111118", fg="white",
                 insertbackground="white", font=("Courier",11), relief="flat",
                 bd=0, highlightthickness=1, highlightbackground="#1e1e2e",
                 highlightcolor="#00e5ff").pack(fill="x", pady=(2,12), ipady=8)

        tk.Label(f, text="PASSWORD", bg="#0a0a0f", fg="#64748b",
                 font=("Helvetica", 8, "bold")).pack(anchor="w")
        self.password_var = tk.StringVar()
        tk.Entry(f, textvariable=self.password_var, show="●", bg="#111118", fg="white",
                 insertbackground="white", font=("Courier",11), relief="flat",
                 bd=0, highlightthickness=1, highlightbackground="#1e1e2e",
                 highlightcolor="#00e5ff").pack(fill="x", pady=(2,4), ipady=8)

        self.remember_var = tk.BooleanVar(value=True)
        tk.Checkbutton(f, text="লগইন মনে রাখুন", variable=self.remember_var,
                       bg="#0a0a0f", fg="#64748b", selectcolor="#111118",
                       activebackground="#0a0a0f", font=("Helvetica",9)).pack(anchor="w", pady=(0,16))

        self.login_btn = tk.Button(f, text="লগইন করুন →", bg="#00e5ff", fg="#000",
                                   font=("Helvetica",11,"bold"), relief="flat", cursor="hand2",
                                   command=self._login, pady=10)
        self.login_btn.pack(fill="x")

        self.login_status = tk.Label(f, text="", bg="#0a0a0f", fg="#ef4444",
                                     font=("Helvetica",9), wraplength=300)
        self.login_status.pack(pady=8)

        tk.Label(f, text="সাবস্ক্রিপশন কিনতে ওয়েবসাইট ভিজিট করুন",
                 bg="#0a0a0f", fg="#64748b", font=("Helvetica",8)).pack(pady=(16,0))
        tk.Label(f, text=SERVER_URL, bg="#0a0a0f", fg="#7c3aed",
                 font=("Courier",8)).pack()

    def _build_main(self):
        f = self.main_frame
        for w in f.winfo_children():
            w.destroy()

        # User info
        info = tk.Frame(f, bg="#111118", padx=12, pady=10)
        info.pack(fill="x", pady=(20,12))
        tk.Label(info, text=f"👤 {self.user_data.get('username','')}", bg="#111118",
                 fg="#e2e8f0", font=("Helvetica",10,"bold")).pack(anchor="w")

        expires = self.user_data.get('expires')
        if expires:
            try:
                exp = datetime.fromisoformat(expires)
                days_left = (exp - datetime.utcnow()).days
                tk.Label(info, text=f"⏳ মেয়াদ: {exp.strftime('%d/%m/%Y')} ({days_left} দিন বাকি)",
                         bg="#111118", fg="#10b981", font=("Helvetica",9)).pack(anchor="w", pady=(2,0))
            except:
                pass

        # Status indicator
        self.status_frame = tk.Frame(f, bg="#0a0a0f")
        self.status_frame.pack(pady=20)

        self.status_circle = tk.Canvas(self.status_frame, width=120, height=120,
                                        bg="#0a0a0f", highlightthickness=0)
        self.status_circle.pack()
        self._draw_status_circle(False)

        self.status_label = tk.Label(f, text="সংযুক্ত নয়", bg="#0a0a0f", fg="#64748b",
                                     font=("Helvetica",12,"bold"))
        self.status_label.pack()

        self.bandwidth_label = tk.Label(f, text="", bg="#0a0a0f", fg="#64748b",
                                        font=("Courier",9))
        self.bandwidth_label.pack(pady=4)

        # Connect button
        self.connect_btn = tk.Button(f, text="⚡ CONNECT", bg="#00e5ff", fg="#000",
                                     font=("Helvetica",13,"bold"), relief="flat", cursor="hand2",
                                     command=self._toggle_connect, pady=14, width=20)
        self.connect_btn.pack(pady=20)

        # Logout
        tk.Button(f, text="Logout", bg="#111118", fg="#64748b",
                  font=("Helvetica",9), relief="flat", cursor="hand2",
                  command=self._logout).pack()

    def _draw_status_circle(self, connected):
        c = self.status_circle
        c.delete("all")
        color = "#10b981" if connected else "#1e1e2e"
        glow = "#10b98133" if connected else "#1e1e2e33"
        c.create_oval(10,10,110,110, fill=glow, outline="")
        c.create_oval(25,25,95,95, fill=color, outline="")
        icon = "🔒" if connected else "🔓"
        c.create_text(60,60, text=icon, font=("Helvetica",22))

    def _login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        if not username or not password:
            self.login_status.config(text="Username এবং Password দিন")
            return
        self.login_btn.config(text="চেক করছি...", state="disabled")
        self.login_status.config(text="")
        threading.Thread(target=self._do_login, args=(username, password), daemon=True).start()

    def _do_login(self, username, password):
        try:
            r = requests.post(f"{SERVER_URL}/api/status",
                              json={"username": username, "password": password}, timeout=10)
            data = r.json()
            if data.get('ok') and data.get('active'):
                self.user_data = {**data, "username": username, "password": password}
                if self.remember_var.get():
                    self._save_session(username, password)
                self.root.after(0, self._show_main)
            elif data.get('ok') and not data.get('active'):
                self.root.after(0, lambda: self.login_status.config(
                    text="সাবস্ক্রিপশন নেই বা মেয়াদ শেষ। ওয়েবসাইটে Plan কিনুন।"))
                self.root.after(0, lambda: self.login_btn.config(text="লগইন করুন →", state="normal"))
            else:
                msg = data.get('msg', 'লগইন ব্যর্থ')
                self.root.after(0, lambda: self.login_status.config(text=msg))
                self.root.after(0, lambda: self.login_btn.config(text="লগইন করুন →", state="normal"))
        except Exception as e:
            self.root.after(0, lambda: self.login_status.config(text="সার্ভারে সংযোগ ব্যর্থ"))
            self.root.after(0, lambda: self.login_btn.config(text="লগইন করুন →", state="normal"))

    def _show_main(self):
        self.login_frame.pack_forget()
        self._build_main()
        self.main_frame.pack(fill="both", expand=True)

    def _toggle_connect(self):
        if self.connected:
            self._disconnect()
        else:
            self._connect()

    def _connect(self):
        self.connect_btn.config(text="সংযুক্ত হচ্ছে...", state="disabled")
        threading.Thread(target=self._do_connect, daemon=True).start()

    def _do_connect(self):
        try:
            r = requests.post(f"{SERVER_URL}/api/proxy",
                              json={"username": self.user_data['username'],
                                    "password": self.user_data['password'],
                                    "mb_used": self.mb_used}, timeout=10)
            data = r.json()
            if not data.get('ok'):
                self.root.after(0, lambda: messagebox.showerror("ত্রুটি", data.get('msg','সংযোগ ব্যর্থ')))
                self.root.after(0, lambda: self.connect_btn.config(text="⚡ CONNECT", state="normal"))
                return

            host = data['host']
            port = data['port']
            user = data['username']
            pwd  = data['password']

            # Set system proxy via Windows registry (SOCKS5)
            self._set_windows_proxy(host, port, user, pwd)
            self.mb_used = 0.0
            self.connected = True
            self.root.after(0, self._update_connected_ui)
            # Bandwidth tracking loop
            threading.Thread(target=self._track_bandwidth, daemon=True).start()

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("ত্রুটি", "সার্ভারে সংযোগ ব্যর্থ"))
            self.root.after(0, lambda: self.connect_btn.config(text="⚡ CONNECT", state="normal"))

    def _set_windows_proxy(self, host, port, user, pwd):
        """Set SOCKS5 proxy via Windows registry"""
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                  r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
                                  0, winreg.KEY_SET_VALUE)
            # For SOCKS5, use ProxyServer with socks= prefix
            proxy_str = f"socks={host}:{port}"
            winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, proxy_str)
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(key)
            # Notify Windows of change
            import ctypes
            ctypes.windll.wininet.InternetSetOptionW(0, 95, 0, 0)  # INTERNET_OPTION_SETTINGS_CHANGED
            ctypes.windll.wininet.InternetSetOptionW(0, 37, 0, 0)  # INTERNET_OPTION_REFRESH
        except Exception as e:
            print(f"Proxy set error: {e}")

    def _disconnect(self):
        self._clear_windows_proxy()
        self.connected = False
        # Report bandwidth to server
        threading.Thread(target=self._report_bandwidth, daemon=True).start()
        self._update_disconnected_ui()

    def _clear_windows_proxy(self):
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                  r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
                                  0, winreg.KEY_SET_VALUE)
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            import ctypes
            ctypes.windll.wininet.InternetSetOptionW(0, 95, 0, 0)
            ctypes.windll.wininet.InternetSetOptionW(0, 37, 0, 0)
        except:
            pass

    def _track_bandwidth(self):
        """Approximate bandwidth tracking"""
        import psutil
        try:
            old = psutil.net_io_counters()
            while self.connected:
                time.sleep(5)
                new = psutil.net_io_counters()
                diff_mb = (new.bytes_sent + new.bytes_recv - old.bytes_sent - old.bytes_recv) / (1024*1024)
                self.mb_used += diff_mb
                old = new
                self.root.after(0, lambda mb=self.mb_used: self.bandwidth_label.config(
                    text=f"📊 এই সেশনে: {mb:.2f} MB ব্যবহার"))
        except:
            pass

    def _report_bandwidth(self):
        try:
            requests.post(f"{SERVER_URL}/api/proxy",
                         json={"username": self.user_data['username'],
                               "password": self.user_data['password'],
                               "mb_used": self.mb_used}, timeout=5)
        except:
            pass

    def _update_connected_ui(self):
        self._draw_status_circle(True)
        self.status_label.config(text="সংযুক্ত ✓", fg="#10b981")
        self.connect_btn.config(text="🔴 DISCONNECT", bg="#ef4444", fg="white", state="normal")

    def _update_disconnected_ui(self):
        self._draw_status_circle(False)
        self.status_label.config(text="সংযুক্ত নয়", fg="#64748b")
        self.bandwidth_label.config(text="")
        self.connect_btn.config(text="⚡ CONNECT", bg="#00e5ff", fg="#000", state="normal")

    def _logout(self):
        if self.connected:
            self._disconnect()
        self._clear_saved_session()
        self.user_data = None
        self.main_frame.pack_forget()
        self.login_frame.pack(fill="both", expand=True)
        self.login_btn.config(text="লগইন করুন →", state="normal")

    def _save_session(self, username, password):
        try:
            with open(self.session_file, 'w') as f:
                json.dump({"username": username, "password": password}, f)
        except:
            pass

    def _load_saved_session(self):
        try:
            with open(self.session_file) as f:
                data = json.load(f)
            self.username_var.set(data['username'])
            self.password_var.set(data['password'])
            # Auto-login
            self.root.after(500, self._login)
        except:
            pass

    def _clear_saved_session(self):
        try:
            os.remove(self.session_file)
        except:
            pass

    def on_close(self):
        if self.connected:
            self._disconnect()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ProxyBDApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
