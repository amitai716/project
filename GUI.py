import tkinter as tk

class UltimateTTT_GUI:
    def __init__(self, root, controller):
        self.root = root
        self.controller = controller
        self.buttons = []
        self.status_label = None
        self.timer_label = None
        self.score_label = None
        self.move_log = None
        self.log_frame = None
        self.game_frame = None

    def create_widgets(self, turn_time, score_x, score_o):
        header = tk.Frame(self.root)
        header.pack(fill="x", pady=5)
        
        self.status_label = tk.Label(header, text="Initializing...", font=("Arial", 10, "bold"))
        self.status_label.pack(side="left", padx=10)
        
        self.toggle_btn = tk.Button(header, text="Show History", command=self.controller.toggle_history)
        self.toggle_btn.pack(side="left", padx=20)
        
        timer_text = "∞" if turn_time == 0 else f"{turn_time}s"
        self.timer_label = tk.Label(header, text=f"Time: {timer_text}", font=("Arial", 10, "bold"))
        self.timer_label.pack(side="right", padx=10)

        container = tk.Frame(self.root)
        container.pack()
        
        self.game_frame = tk.Frame(container, bg="black", padx=5, pady=5)
        self.game_frame.pack(side="left")

        self.log_frame = tk.Frame(container, padx=10)
        tk.Label(self.log_frame, text="Move History", font=("Arial", 10, "bold")).pack()
        self.move_log = tk.Listbox(self.log_frame, width=20, height=15, font=("Courier", 9))
        self.move_log.pack()
        self.move_log.bind('<<ListboxSelect>>', self.controller.on_history_click)

        self.buttons = []
        for b in range(9):
            sub_frame = tk.Frame(self.game_frame, bd=2, relief="sunken", bg="#772222")
            sub_frame.grid(row=b//3, column=b%3, padx=5, pady=5)
            board_btns = []
            for s in range(9):
                btn = tk.Button(sub_frame, text="", width=4, height=2, font=("Arial", 10, "bold"), bg="white",
                               command=lambda b=b, s=s: self.controller.handle_click(b, s))
                btn.grid(row=s//3, column=s%3)
                btn.bind("<Enter>", lambda e, b=b, s=s: self.controller.on_hover(b, s))
                btn.bind("<Leave>", lambda e, b=b, s=s: self.controller.on_leave(b, s))
                board_btns.append(btn)
            self.buttons.append(board_btns)

        self.score_label = tk.Label(self.root, text=f"Score - X: {score_x} | O: {score_o}", font=("Arial", 10))
        self.score_label.pack(pady=5)