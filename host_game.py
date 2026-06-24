import socket
import threading
import tkinter as tk
from tkinter import messagebox
import random
import winsound
from cryptography.fernet import Fernet
from Encrypt import Encrypt
from GUI import UltimateTTT_GUI

class UltimateTTT_Host:
    HOST = "127.0.0.1"
    PORT = 5555

    def __init__(self, root):
        self.root = root
        self.root.title("Ultimate TTT - HOST")
        self.gui = UltimateTTT_GUI(self.root, self)
        self.generated_key = Fernet.generate_key()
        self.cipher = Encrypt(key=self.generated_key)
        self.score_x, self.score_o = 0, 0
        self.timer_id = None
        self.turn_time = 30
        self.history_visible = False
        self.ready_to_restart = False
        self.match_starter = 'X'
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.show_home_page()

    def on_closing(self):
        try:
            if hasattr(self, 'conn'):
                self.conn.send(self.cipher.encrypt("QUIT"))
        except: pass
        self.root.destroy()

    def show_home_page(self):
        self.home_frame = tk.Frame(self.root, padx=20, pady=20)
        self.home_frame.pack()
        tk.Label(self.home_frame, text="ULTIMATE TIC-TAC-TOE", font=("Arial", 18, "bold")).pack(pady=10)
        btn_frame = tk.Frame(self.home_frame)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="No Time", width=15, command=lambda: self.start_hosting(0)).pack(pady=2)
        tk.Button(btn_frame, text="Easy (60s)", width=15, command=lambda: self.start_hosting(60)).pack(pady=2)
        tk.Button(btn_frame, text="Medium (40s)", width=15, command=lambda: self.start_hosting(40)).pack(pady=2)
        tk.Button(btn_frame, text="Hard (20s)", width=15, command=lambda: self.start_hosting(20)).pack(pady=2)

    def start_hosting(self, time_val):
        self.turn_time = time_val
        self.home_frame.destroy()
        self.reset_game_state()
        self.gui.create_widgets(self.turn_time, self.score_x, self.score_o)
        self.setup_network()

    def reset_game_state(self):
        self.boards = [[' ' for _ in range(9)] for _ in range(9)]
        self.big_board = [' ' for _ in range(9)]
        self.next_board = -1 
        is_client = hasattr(self, 'SERVER_IP')
        self.my_symbol = 'O' if is_client else 'X'
        self.opp_symbol = 'X' if is_client else 'O'
        self.my_turn = (self.my_symbol == self.match_starter)
        self.time_left = self.turn_time
        self.ready_to_restart = False

    def setup_network(self):
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.server.bind((self.HOST, self.PORT))
            self.server.listen(1)
            self.gui.status_label.config(text="Waiting for Player 2...", fg="orange")
            threading.Thread(target=self.accept_connection, daemon=True).start()
        except Exception as e: messagebox.showerror("Error", f"Server Error: {e}")

    def accept_connection(self):
        self.conn, addr = self.server.accept()
        key_msg = f"KEY:{self.generated_key.decode()}"
        self.conn.send(key_msg.encode())
        self.conn.send(self.cipher.encrypt(f"DIFF:{self.turn_time}"))
        self.root.after(0, self.start_timer)
        self.root.after(0, lambda: self.gui.status_label.config(text="Connected!", fg="blue"))
        threading.Thread(target=self.receive_moves, daemon=True).start()

    def toggle_history(self):
        if self.history_visible:
            self.gui.log_frame.pack_forget()
        else:
            self.gui.log_frame.pack(side="right", fill="y")
        self.history_visible = not self.history_visible

    def on_history_click(self, event):
        selection = self.gui.move_log.curselection()
        if selection:
            text = self.gui.move_log.get(selection[0])
            try:
                parts = text.split()
                b, s = int(parts[1][1:]), int(parts[2][1:])
                self.flash_square(b, s)
            except: pass

    def flash_square(self, b, s):
        orig = self.gui.buttons[b][s].cget("bg")
        self.gui.buttons[b][s].config(bg="yellow")
        self.root.after(800, lambda: self.gui.buttons[b][s].config(bg=orig))

    def on_hover(self, b, s):
        if self.my_turn and self.boards[b][s] == ' ' and (self.next_board == -1 or b == self.next_board) and self.big_board[b] == ' ':
            self.gui.buttons[b][s].config(bg="#e1f5fe")

    def on_leave(self, b, s):
        if (self.next_board == -1 or b == self.next_board) and self.big_board[b] == ' ' and self.boards[b][s] == ' ':
            self.gui.buttons[b][s].config(bg="white")

    def handle_click(self, b, s):
        if self.my_turn and self.boards[b][s] == ' ' and (self.next_board == -1 or b == self.next_board):
            self.apply_move(b, s, self.my_symbol)
            try: self.conn.send(self.cipher.encrypt(f"{b},{s}"))
            except: pass

    def apply_move(self, b, s, symbol):
        self.boards[b][s] = symbol
        btn = self.gui.buttons[b][s]
        btn.config(text=symbol, state="disabled", disabledforeground="blue" if symbol == 'X' else "red", bg="#f0f0f0")
        self.gui.move_log.insert(tk.END, f"{symbol}: B{b} S{s}")
        res = self.check_winner(self.boards[b])
        if res:
            self.big_board[b] = res
            self.highlight_board(b, res)
        winner = self.check_winner(self.big_board)
        if winner:
            if self.timer_id: self.root.after_cancel(self.timer_id)
            self.handle_game_over(winner)
        else:
            self.next_board = s if self.big_board[s] == ' ' else -1
            self.my_turn = not self.my_turn
            if self.my_turn: winsound.Beep(600, 200)
            self.time_left = self.turn_time
            self.update_ui_state()
            self.start_timer()

    def start_timer(self):
        if self.timer_id: self.root.after_cancel(self.timer_id)
        if self.turn_time == 0:
            self.gui.timer_label.config(text="Time: ∞", fg="black")
            return
        if self.time_left > 0:
            if self.my_turn and self.time_left <= 5: winsound.Beep(1000, 150) 
            self.gui.timer_label.config(text=f"Time: {self.time_left}s", fg="red" if self.time_left <= 5 else "black")
            self.time_left -= 1
            self.timer_id = self.root.after(1000, self.start_timer)
        else:
            if self.my_turn: self.handle_timeout()

    def handle_timeout(self):
        valid_moves = []
        for b in range(9):
            if (self.next_board == -1 or b == self.next_board) and self.big_board[b] == ' ':
                for s in range(9):
                    if self.boards[b][s] == ' ': valid_moves.append((b, s))
        if valid_moves:
            b, s = random.choice(valid_moves)
            self.apply_move(b, s, self.my_symbol)
            try: self.conn.send(self.cipher.encrypt(f"{b},{s}"))
            except: pass

    def receive_moves(self):
        while True:
            try:
                raw_data = self.conn.recv(4096)
                if not raw_data: break
                data = self.cipher.decrypt(raw_data)
                if data == "WANT_RESTART": self.ready_to_restart = True
                elif data == "QUIT": self.root.after(0, self.root.destroy)
                elif data == "RESET": self.root.after(0, self.reset_ui)
                elif "," in data:
                    b, s = map(int, data.split(','))
                    self.root.after(0, self.apply_move, b, s, self.opp_symbol)
            except: break

    def handle_game_over(self, winner):
        if self.timer_id: self.root.after_cancel(self.timer_id)
        if winner == 'X': self.score_x += 1
        elif winner == 'O': self.score_o += 1
        self.gui.score_label.config(text=f"Score - X: {self.score_x} | O: {self.score_o}")
        
        if winner == 'TIE': msg = "תיקו! משחק טוב לשניכם."
        elif winner == self.my_symbol: msg = "ניצחת! כל הכבוד!"
        else: msg = "הפסדת! נסה שוב."
        
        messagebox.showinfo("סיום משחק", msg)
        ans = messagebox.askyesno("Game Over", "האם תרצה לשחק שוב?")
        
        if ans:
            self.match_starter = 'O' if self.match_starter == 'X' else 'X'
            self.conn.send(self.cipher.encrypt("WANT_RESTART"))
            if self.ready_to_restart:
                self.conn.send(self.cipher.encrypt("RESET"))
                self.reset_ui()
            else: self.gui.status_label.config(text="Waiting for Opponent...", fg="orange")
        else:
            try: self.conn.send(self.cipher.encrypt("QUIT"))
            except: pass
            self.root.destroy()

    def reset_ui(self):
        self.reset_game_state()
        self.gui.move_log.delete(0, tk.END)
        for b_list in self.gui.buttons:
            for btn in b_list: btn.config(text="", state="normal", bg="white")
        if self.my_turn: winsound.Beep(600, 200)
        self.update_ui_state()
        self.start_timer()

    def highlight_board(self, b, winner):
        color = "#add8e6" if winner == 'X' else "#ffcccb"
        if winner == 'TIE': color = "#d3d3d3"
        for btn in self.gui.buttons[b]: btn.config(bg=color)

    def update_ui_state(self):
        status = "Your turn" if self.my_turn else f"Turn: {self.my_symbol}"
        color = "blue" if self.my_turn and self.my_symbol == 'X' else "red" if self.my_turn else "gray"
        self.gui.status_label.config(text=status, fg=color)
        for b in range(9):
            for s in range(9):
                btn = self.gui.buttons[b][s]
                if self.big_board[b] != ' ' or self.boards[b][s] != ' ': btn.config(state="disabled")
                elif self.next_board == -1 or b == self.next_board: btn.config(state="normal", bg="white")
                else: btn.config(state="disabled", bg="#B1B1B1")

    def check_winner(self, board):
        wins = [(0,1,2), (3,4,5), (6,7,8), (0,3,6), (1,4,7), (2,5,8), (0,4,8), (2,4,6)]
        for w in wins:
            if board[w[0]] == board[w[1]] == board[w[2]] != ' ' and board[w[0]] != 'TIE': return board[w[0]]
        return 'TIE' if ' ' not in board else None

if __name__ == "__main__":
    root = tk.Tk()
    app = UltimateTTT_Host(root)
    root.mainloop()
