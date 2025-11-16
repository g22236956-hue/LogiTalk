import socket
import threading
import tkinter as tk
from tkinter import simpledialog, scrolledtext, messagebox

SERVER_HOST = "127.0.0.1"  # IP сервера
SERVER_PORT = 8080


class ChatClient:
    def __init__(self, master):
        self.master = master
        self.master.title("Чат")
        self.master.geometry("500x400")
        self.master.protocol("WM_DELETE_WINDOW", self.on_close)

        # === Графические элементы ===
        self.text_area = scrolledtext.ScrolledText(master, state='disabled', wrap=tk.WORD)
        self.text_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        self.entry = tk.Entry(master)
        self.entry.pack(padx=10, pady=(0, 10), fill=tk.X)
        self.entry.bind("<Return>", self.send_message)

        self.username = simpledialog.askstring("Ваше ім'я", "Введіть ім'я:", parent=self.master)
        if not self.username:
            messagebox.showerror("Помилка", "Ім'я не може бути порожнім!")
            master.destroy()
            return

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.sock.connect((SERVER_HOST, SERVER_PORT))
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося підключитись до сервера:\n{e}")
            master.destroy()
            return

        # Отправляем JOIN на сервер
        self.sock.sendall(f"JOIN@{self.username}\n".encode())

        # Поток для получения сообщений
        threading.Thread(target=self.receive_messages, daemon=True).start()

        self.add_message("✅ Підключено до сервера. Можна писати повідомлення.")

    # === Вывод сообщений в окно ===
    def add_message(self, message):
        self.text_area.configure(state='normal')
        self.text_area.insert(tk.END, message + "\n")
        self.text_area.configure(state='disabled')
        self.text_area.see(tk.END)

    # === Отправка сообщений ===
    def send_message(self, event=None):
        message = self.entry.get().strip()
        if not message:
            return
        try:
            self.sock.sendall(f"TEXT@{self.username}@{message}\n".encode())
        except:
            self.add_message("❌ Втрата з'єднання із сервером.")
            self.master.destroy()
        self.entry.delete(0, tk.END)

    # === Получение сообщений от сервера ===
    def receive_messages(self):
        while True:
            try:
                data = self.sock.recv(4096)
                if not data:
                    break
                lines = data.decode().strip().split("\n")
                for line in lines:
                    self.handle_line(line)
            except:
                break
        self.add_message("🔴 З'єднання з сервером розірвано.")

    # === Разбор входящих сообщений ===
    def handle_line(self, line):
        if not line:
            return
        parts = line.split("@", 3)
        msg_type = parts[0]

        if msg_type == "TEXT" and len(parts) >= 3:
            author = parts[1]
            message = parts[2]
            self.add_message(f"{author}: {message}")

        elif msg_type == "JOIN" and len(parts) >= 2:
            username = parts[1]
            self.add_message(f"🟢 {username} приєднався до чату")

        elif msg_type == "LEAVE" and len(parts) >= 2:
            username = parts[1]
            self.add_message(f"🔴 {username} покинув чат")

        elif msg_type == "PRIVATE" and len(parts) >= 4:
            sender = parts[1]
            message = parts[3]
            self.add_message(f"💬 (особисто від {sender}): {message}")

        elif msg_type == "SYSTEM" and len(parts) >= 2:
            message = parts[1]
            self.add_message(f"⚙️ {message}")

        else:
            self.add_message(line)

    # === Закрытие клиента ===
    def on_close(self):
        try:
            self.sock.close()
        except:
            pass
        self.master.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ChatClient(root)
    root.mainloop()
