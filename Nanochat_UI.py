import tkinter as tk
from tkinter import scrolledtext
import threading
import requests
import json
import os

class SimpleChat:
    def __init__(self, root):
        self.root = root
        self.root.title("Nanobot Chat (Gemini)")
        self.root.geometry("600x650")
        
        # Find API key and model automatically
        self.api_key, self.model = self.find_config()
        
        # UI Setup
        tk.Label(root, text="💬 Nanobot Chat (Gemini)", font=("Arial", 16, "bold")).pack(pady=10)
        
        # Chat display
        self.chat = scrolledtext.ScrolledText(root, wrap='word', state='disabled', font=("Arial", 11))
        self.chat.pack(fill='both', expand=True, padx=15, pady=10)
        self.chat.tag_config("user", background="#0078d4", foreground="white")
        self.chat.tag_config("bot", background="#e5e5e5", foreground="black")
        
        # Input area
        input_frame = tk.Frame(root)
        input_frame.pack(fill='x', padx=15, pady=15)
        
        self.entry = tk.Entry(input_frame, font=("Arial", 12))
        self.entry.pack(side='left', fill='x', expand=True, ipady=8)
        self.entry.bind('<Return>', self.send)
        self.entry.focus()
        
        tk.Button(input_frame, text="Send", command=self.send, 
                 bg="#0078d4", fg="white", font=("Arial", 10, "bold")).pack(side='right', padx=(10,0))
        
        # Status
        self.status = tk.Label(root, text="Ready", fg="gray")
        self.status.pack(pady=5)
        
        # Initial message
        self.add_bot(f"Hello! I'm Nanobot, powered by Gemini ({self.model}). How can I help you?")
        
        if not self.api_key:
            self.add_bot("⚠️ WARNING: No Gemini API key found. Please add your GEMINI_API_KEY to D:\\rarara\\config.json")
    
    def find_config(self):
        """Look for Gemini API key and model in common locations"""
        api_key = ""
        model = "gemini-1.5-flash" # Default Gemini model
        
        # 1. D:\rarara\config.json
        try:
            with open(r"D:\rarara\config.json") as f:
                cfg = json.load(f)
                if "GEMINI_API_KEY" in cfg:
                    api_key = cfg["GEMINI_API_KEY"]
                if "GEMINI_MODEL" in cfg:
                    model = cfg["GEMINI_MODEL"]
        except: pass
        
        # 2. Environment variable (override if set)
        env_key = os.environ.get("GEMINI_API_KEY", "")
        if env_key: api_key = env_key
        
        env_model = os.environ.get("GEMINI_MODEL", "")
        if env_model: model = env_model

        # 3. Nanobot workspace config (less likely for Gemini, but good to check)
        try:
            with open(r"C:\Users\Client\.nanobot\workspace\config.json") as f:
                cfg = json.load(f)
                if "GEMINI_API_KEY" in cfg:
                    api_key = cfg["GEMINI_API_KEY"]
                if "GEMINI_MODEL" in cfg:
                    model = cfg["GEMINI_MODEL"]
        except: pass
        
        return api_key, model
    
    def add_user(self, text):
        self.chat.config(state='normal')
        self.chat.insert('end', "You: ", "user")
        self.chat.insert('end', text + "\n\n", "user")
        self.chat.see('end')
        self.chat.config(state='disabled')
    
    def add_bot(self, text):
        self.chat.config(state='normal')
        self.chat.insert('end', "Nanobot: ", "bot")
        self.chat.insert('end', text + "\n\n", "bot")
        self.chat.see('end')
        self.chat.config(state='disabled')
    
    def send(self, event=None):
        msg = self.entry.get().strip()
        if not msg: return
        
        self.entry.delete(0, 'end')
        self.add_user(msg)
        self.status.config(text="Thinking...")
        
        threading.Thread(target=self.get_response, args=(msg,), daemon=True).start()
    
    def get_response(self, msg):
        if not self.api_key:
            self.root.after(0, lambda: self.add_bot("❌ No Gemini API key configured. Please add your GEMINI_API_KEY to D:\\rarara\\config.json"))
            self.root.after(0, lambda: self.status.config(text="No API key"))
            return
        
        try:
            # Gemini API endpoint
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
            
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {"text": msg}
                        ]
                    }
                ],
                "generationConfig": {
                    "maxOutputTokens": 4096,
                    "temperature": 0.7,
                    "topP": 0.95,
                    "topK": 60
                }
            }
            
            resp = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=30
            )
            
            if resp.status_code == 200:
                data = resp.json()
                if 'candidates' in data and len(data['candidates']) > 0:
                    answer = data['candidates'][0]['content']['parts'][0]['text']
                    self.root.after(0, lambda: self.add_bot(answer))
                    self.root.after(0, lambda: self.status.config(text="Ready"))
                else:
                    self.root.after(0, lambda: self.add_bot(f"❌ Gemini API: No content in response. Details: {data}"))
                    self.root.after(0, lambda: self.status.config(text="Error"))
            else:
                err_detail = ""
                try:
                    err_json = resp.json()
                    err_detail = err_json.get("error", {}).get("message", str(err_json))
                except:
                    err_detail = resp.text[:200] if resp.text else f"HTTP {resp.status_code}"
                
                self.root.after(0, lambda: self.add_bot(f"❌ Gemini API error {resp.status_code}: {err_detail}"))
                self.root.after(0, lambda: self.status.config(text="Error"))
        except Exception as e:
            self.root.after(0, lambda: self.add_bot(f"❌ Error: {str(e)}"))
            self.root.after(0, lambda: self.status.config(text="Error"))


if __name__ == "__main__":
    root = tk.Tk()
    app = SimpleChat(root)
    root.mainloop()
