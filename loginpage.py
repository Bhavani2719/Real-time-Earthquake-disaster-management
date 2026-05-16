import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk  # Optional (for logo support)

# ---------------- Configuration ----------------
APP_TITLE = "Earthquake Detection and Safety System"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


# ---------------- Login Page Class ----------------
class LoginPage(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("600x400")
        self.configure(bg="#f0f6ff")
        self.resizable(False, False)

        # Gradient header
        self.header = tk.Canvas(self, height=100, bg="#0078d7", highlightthickness=0)
        self.header.pack(fill="x")
        self.header.create_text(
            300, 50, text=APP_TITLE,
            fill="white", font=("Arial", 16, "bold")
        )

        # Frame for login elements
        self.frame = tk.Frame(self, bg="white", bd=2, relief="ridge")
        self.frame.place(relx=0.5, rely=0.55, anchor="center", width=350, height=220)

        # Title
        tk.Label(
            self.frame, text="Admin Login", bg="white",
            font=("Arial", 14, "bold"), fg="#0078d7"
        ).pack(pady=(15, 10))

        # Username field
        tk.Label(self.frame, text="Username", bg="white", font=("Arial", 10)).pack()
        self.username_entry = tk.Entry(self.frame, width=30, font=("Arial", 11))
        self.username_entry.pack(pady=5)

        # Password field
        tk.Label(self.frame, text="Password", bg="white", font=("Arial", 10)).pack()
        self.password_entry = tk.Entry(self.frame, width=30, show="*", font=("Arial", 11))
        self.password_entry.pack(pady=5)

        # Login button
        self.login_button = tk.Button(
            self.frame, text="Login",
            bg="#0078d7", fg="white",
            activebackground="#005fa3", activeforeground="white",
            font=("Arial", 11, "bold"), width=20,
            command=self.validate_login
        )
        self.login_button.pack(pady=(15, 5))

        # Footer note
        tk.Label(
            self, text="© 2025 Earthquake Safety AI System", bg="#f0f6ff",
            font=("Arial", 9), fg="gray"
        ).pack(side="bottom", pady=10)

    def validate_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()

        if not username or not password:
            messagebox.showwarning("Input Required", "Please enter both username and password.")
            return

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            messagebox.showinfo("Login Successful", "Welcome Admin!")
            self.destroy()  # Close login window
            self.open_main_dashboard()
        else:
            messagebox.showerror("Access Denied", "Invalid credentials. Try again.")
            self.password_entry.delete(0, tk.END)

    def open_main_dashboard(self):
        import main  # Import your main GUI (must exist in same directory)
        main.EarthquakeApp(tk.Tk())  # Launch main app


# ---------------- Entry Point ----------------
if __name__ == "__main__":
    app = LoginPage()
    app.mainloop()
