import socket
import threading
import tkinter as tk
from tkinter import messagebox
from host_game import UltimateTTT_Host, Encrypt
from GUI import UltimateTTT_GUI

class UltimateTTT_Client(UltimateTTT_Host):
    SERVER_IP = '127.0.0.1'
    PORT = 5555

    def __init__(self, root):
        self.root = root
        self.root.title("Ultimate TTT - CLIENT")
        self.gui = UltimateTTT_GUI(self.root, self)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.cipher = Encrypt(key=None)
        self.score_x, self.score_o = 0, 0
        self.timer_id = None
        self.turn_time = 30 
        self.history_visible = False
        self.ready_to_restart = False
        self.match_starter = 'X'
        self.waiting_label = tk.Label(root, text="Connecting to Host...", font=("Arial", 14))
        self.waiting_label.pack(pady=50)
        self.setup_client_network()

    def setup_client_network(self):
        self.conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.conn.connect((self.SERVER_IP, self.PORT))
            raw_key_data = self.conn.recv(1024).decode()
            if raw_key_data.startswith("KEY:"):
                actual_key = raw_key_data.split(":")[1].encode()
                self.cipher = Encrypt(key=actual_key)
            raw_data = self.conn.recv(4096)
            data = self.cipher.decrypt(raw_data)
            
            if data.startswith("DIFF:"):
                self.turn_time = int(data.split(":")[1])
            self.waiting_label.destroy()
            self.reset_game_state()
            self.my_turn, self.my_symbol, self.opp_symbol = False, 'O', 'X'
            self.gui.create_widgets(self.turn_time, self.score_x, self.score_o)
            self.start_timer()
            threading.Thread(target=self.receive_moves, daemon=True).start()
            self.update_ui_state()
        except Exception as e: 
            messagebox.showerror("Error", f"Could not connect to Host. Error: {e}")
            self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = UltimateTTT_Client(root)
    root.mainloop()