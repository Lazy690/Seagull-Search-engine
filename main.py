import tkinter as tk
from tkinter import font
import sqlite3 as sq
import search_engine as sea
from tkinter import messagebox

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("My Tkinter App")
        self.geometry("900x600")

        # container for all frames (pages)
        self.container = tk.Frame(self)
        self.container.pack(fill="both", expand=True)

        self.frames = {}
        for F in (MainMenu, SearchPage, CrawlersPage):
            frame = F(self.container, self)
            self.frames[F] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame(MainMenu)

    def show_frame(self, page):
        frame = self.frames[page]
        frame.tkraise()

class MainMenu(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        # Centering container
        container = tk.Frame(self)
        container.pack(expand=True)

        tk.Label(container, text="Main Menu", font=("Arial", 20, "bold")).pack(pady=20)

        tk.Button(container, text="Search", width=20,
                  command=lambda: controller.show_frame(SearchPage)).pack(pady=10)

        tk.Button(container, text="Crawlers", width=20,
                  command=lambda: controller.show_frame(CrawlersPage)).pack(pady=10)

        tk.Button(container, text="Exit", width=20,
                  command=controller.destroy).pack(pady=10)

class SearchPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)

        # Container for top widgets
        top_container = tk.Frame(self)
        top_container.pack(pady=10)

        tk.Label(top_container, text="Search Page", font=("Arial", 20, "bold")).pack(pady=10)

        self.entry = tk.Entry(top_container, width=50, font=("Arial", 12))
        self.entry.pack(pady=5)

        tk.Button(top_container, text="Search", width=15, font=("Arial", 12),
                  command=self.show_results).pack(pady=5)

        # Scrollable results container
        results_container = tk.Frame(self)
        results_container.pack(fill="both", expand=True, padx=50, pady=10)

        self.results_canvas = tk.Canvas(results_container)
        self.v_scrollbar = tk.Scrollbar(results_container, orient="vertical", command=self.results_canvas.yview)
        self.h_scrollbar = tk.Scrollbar(results_container, orient="horizontal", command=self.results_canvas.xview)

        self.results_canvas.configure(yscrollcommand=self.v_scrollbar.set, xscrollcommand=self.h_scrollbar.set)

        # Pack scrollbars
        self.v_scrollbar.pack(side="right", fill="y")
        self.h_scrollbar.pack(side="bottom", fill="x")
        self.results_canvas.pack(side="left", fill="both", expand=True)

        # Frame inside canvas for widgets
        self.results_frame = tk.Frame(self.results_canvas)
        self.results_canvas.create_window((0, 0), window=self.results_frame, anchor="nw")

        self.results_frame.bind("<Configure>", self._on_frame_configure)
        self.results_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Back button
        back_container = tk.Frame(self)
        back_container.pack(pady=10)
        tk.Button(back_container, text="Back", width=15, font=("Arial", 12),
                  command=lambda: controller.show_frame(MainMenu)).pack()

    def _on_frame_configure(self, event):
        # Update scrollable region
        self.results_canvas.configure(scrollregion=self.results_canvas.bbox("all"))

    def _on_mousewheel(self, event):
        # Vertical scroll
        self.results_canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def show_results(self):
        # Clear previous results
        for widget in self.results_frame.winfo_children():
            widget.destroy()

        stop_words = sea.open_stop_words()
        conn = sq.connect("index.db")
        c = conn.cursor()
        user_input = self.entry.get()

        results = sea.search(user_input, c, stop_words)

        result_pack = []
        for doc_id, score in results:
            url = c.execute("SELECT url, title FROM doc_info WHERE doc_id = ?", (doc_id,)).fetchone()
            result_pack.append((doc_id, url[1], url[0], round(score, 2)))

        # Display results
        for doc_id, title, url, score in result_pack[:20]:
            tk.Label(self.results_frame, text=title, font=("Arial", 14, "bold"),
                     anchor="center", justify="center").pack(pady=(10, 0))
            tk.Label(self.results_frame, text=url, font=("Arial", 10), fg="gray",
                     anchor="center", justify="center").pack(pady=(0,5))
            tk.Label(self.results_frame, text=f"Score: {score}", font=("Arial", 10, "italic"), fg="blue",
                     anchor="center", justify="center").pack(pady=(0,5))
            tk.Frame(self.results_frame, height=1, bg="black").pack(fill="x", padx=200, pady=5)

        conn.close()


class CrawlersPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        container = tk.Frame(self)
        container.pack(expand=True)

        tk.Label(container, text="Crawlers Page", font=("Arial", 20, "bold")).pack(pady=20)
        tk.Label(container, text="Under construction", font=("Arial", 16)).pack(pady=20)
        tk.Button(container, text="Back", width=15, font=("Arial", 12),
                  command=lambda: controller.show_frame(MainMenu)).pack(pady=10)

if __name__ == "__main__":
    app = App()
    app.mainloop()
