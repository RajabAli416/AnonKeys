import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import ctypes
import main  # Secure backend logic

# Enable High DPI Awareness on Windows
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

class ModernButton(tk.Button):
    def __init__(self, master, **kwargs):
        self.original_bg = kwargs.get('bg', '#0078d4')
        self.hover_bg = kwargs.pop('hover_bg', '#005a9e')
        super().__init__(master, **kwargs)
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)

    def on_enter(self, e):
        self['background'] = self.hover_bg

    def on_leave(self, e):
        self['background'] = self.original_bg
    
    # Fix for the config/hover_bg error
    def configure(self, cnf=None, **kw):
        if 'hover_bg' in kw:
            self.hover_bg = kw.pop('hover_bg')
        if 'bg' in kw:
            self.original_bg = kw['bg']
        return super().configure(cnf, **kw)
    
    def config(self, cnf=None, **kw):
        return self.configure(cnf, **kw)

class PasswordManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AnonKeys - Secure Vault")
        self.root.geometry("1100x800")
        self.root.minsize(1050, 750)
        self.root.configure(bg="#121212")
        
        self.master_password = None
        self.editing_id = None
        main.initialize_db()
        
        self.setup_styles()
        self.show_login_screen()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", background="#1e1e1e", foreground="white", fieldbackground="#1e1e1e", font=('Segoe UI', 10), rowheight=40)
        style.configure("Treeview.Heading", background="#2d2d2d", foreground="white", font=('Segoe UI', 10, 'bold'), borderwidth=0)
        style.map("Treeview", background=[('selected', '#0078d4')])
        style.configure("Vertical.TScrollbar", gripcount=0, background="#2d2d2d", darkcolor="#2d2d2d", lightcolor="#2d2d2d", bordercolor="#2d2d2d", arrowcolor="white")

    def show_login_screen(self):
        self.clear_window()
        frame = tk.Frame(self.root, bg="#121212")
        frame.place(relx=0.5, rely=0.5, anchor="center")
        
        tk.Label(frame, text="🔒", font=('Segoe UI', 48), bg="#121212", fg="#0078d4").pack()
        tk.Label(frame, text="AnonKeys", font=('Segoe UI', 24, 'bold'), bg="#121212", fg="white").pack(pady=10)
        
        self.master_entry = tk.Entry(frame, show="*", width=30, font=('Segoe UI', 14), bg="#1e1e1e", fg="white", insertbackground="white", relief="flat", bd=10)
        self.master_entry.pack(pady=20)
        self.master_entry.bind('<Return>', lambda e: self.unlock())
        
        ModernButton(frame, text="UNLOCK VAULT", font=('Segoe UI', 10, 'bold'), bg="#0078d4", fg="white", hover_bg="#005a9e", relief="flat", width=25, height=2, command=self.unlock).pack(pady=5)
        
        tk.Button(frame, text="Forgot Password? Reset Vault", font=('Segoe UI', 9), bg="#121212", fg="#888", borderwidth=0, cursor="hand2", command=self.reset_emergency).pack(pady=20)
        self.master_entry.focus()

    def reset_emergency(self):
        if messagebox.askyesno("DANGER", "This will PERMANENTLY DELETE all your saved passwords.\n\nAre you sure?"):
            main.wipe_vault()
            messagebox.showinfo("Reset", "Vault wiped. You can now set a new Master Password.")
            self.show_login_screen()

    def setup_main_ui(self):
        self.clear_window()
        # Sidebar
        sidebar = tk.Frame(self.root, bg="#1e1e1e", width=85)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False) # Keep fixed width
        tk.Label(sidebar, text="🔑", font=('Segoe UI', 20), bg="#1e1e1e", fg="#0078d4").pack(pady=20)
        
        # Export/Import Icons in Sidebar
        ModernButton(sidebar, text="📤", font=('Segoe UI', 14), bg="#1e1e1e", fg="#888", hover_bg="#2d2d2d", relief="flat", command=self.export_data).pack(pady=(10, 0))
        tk.Label(sidebar, text="EXPORT", font=('Segoe UI', 7, 'bold'), bg="#1e1e1e", fg="#555").pack(pady=(2, 10))

        ModernButton(sidebar, text="📥", font=('Segoe UI', 14), bg="#1e1e1e", fg="#888", hover_bg="#2d2d2d", relief="flat", command=self.import_data).pack(pady=(10, 0))
        tk.Label(sidebar, text="IMPORT", font=('Segoe UI', 7, 'bold'), bg="#1e1e1e", fg="#555").pack(pady=(2, 10))
        
        # Settings at bottom
        tk.Label(sidebar, text="SETTINGS", font=('Segoe UI', 7, 'bold'), bg="#1e1e1e", fg="#555").pack(side=tk.BOTTOM, pady=(0, 20))
        ModernButton(sidebar, text="⚙️", font=('Segoe UI', 14), bg="#1e1e1e", fg="#888", hover_bg="#2d2d2d", relief="flat", command=self.show_settings).pack(side=tk.BOTTOM)
        
        main_content = tk.Frame(self.root, bg="#121212", padx=30, pady=20)
        main_content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        header = tk.Frame(main_content, bg="#121212")
        header.pack(fill=tk.X, side=tk.TOP, pady=(0, 20))
        tk.Label(header, text="Vault Records", font=('Segoe UI', 22, 'bold'), bg="#121212", fg="white").pack(side=tk.LEFT)
        
        search_f = tk.Frame(header, bg="#1e1e1e", padx=10)
        search_f.pack(side=tk.RIGHT)
        tk.Label(search_f, text="🔍", bg="#1e1e1e", fg="#888").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.refresh_table())
        tk.Entry(search_f, textvariable=self.search_var, bg="#1e1e1e", fg="white", insertbackground="white", relief="flat", font=('Segoe UI', 11), width=25).pack(side=tk.LEFT, pady=8)

        footer = tk.Frame(main_content, bg="#121212", pady=15)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        ModernButton(footer, text="📋 COPY PASSWORD", font=('Segoe UI', 9, 'bold'), bg="#2d2d2d", fg="white", hover_bg="#444", width=20, relief="flat", command=self.copy_pw).pack(side=tk.LEFT)
        ModernButton(footer, text="✏️ EDIT SELECTED", font=('Segoe UI', 9, 'bold'), bg="#2d2d2d", fg="white", hover_bg="#444", width=20, relief="flat", command=self.load_edit_data).pack(side=tk.LEFT, padx=15)
        ModernButton(footer, text="🗑️ DELETE", font=('Segoe UI', 9, 'bold'), bg="#121212", fg="#ff4d4d", hover_bg="#2d2d2d", width=12, relief="flat", command=self.delete_data).pack(side=tk.RIGHT)

        self.input_label = tk.Label(main_content, text="ADD NEW ACCOUNT", font=('Segoe UI', 9, 'bold'), bg="#121212", fg="#0078d4")
        self.input_label.pack(anchor="w", pady=(0, 5))
        input_container = tk.Frame(main_content, bg="#1e1e1e", padx=20, pady=20)
        input_container.pack(fill=tk.X, pady=(0, 20))

        fields_f = tk.Frame(input_container, bg="#1e1e1e")
        fields_f.pack(fill=tk.X)
        self.entries = {}
        for lbl, key in [("Platform", "platform"), ("Username", "username"), ("Password", "password"), ("Extra Info", "extra")]:
            f = tk.Frame(fields_f, bg="#1e1e1e")
            f.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)
            tk.Label(f, text=lbl, font=('Segoe UI', 9), bg="#1e1e1e", fg="#888").pack(anchor="w")
            e = tk.Entry(f, bg="#2d2d2d", fg="white", insertbackground="white", relief="flat", font=('Segoe UI', 11))
            e.pack(fill=tk.X, pady=5, ipady=5)
            self.entries[key] = e

        btn_row = tk.Frame(input_container, bg="#1e1e1e")
        btn_row.pack(fill=tk.X, pady=(15, 0)) # Fixed pady here
        ModernButton(btn_row, text="🎲 GENERATE", font=('Segoe UI', 9, 'bold'), bg="#444", fg="white", hover_bg="#555", width=15, relief="flat", command=self.gen_pw).pack(side=tk.LEFT, padx=5)
        self.save_btn = ModernButton(btn_row, text="SAVE ACCOUNT", font=('Segoe UI', 9, 'bold'), bg="#0078d4", fg="white", hover_bg="#005a9e", width=20, relief="flat", command=self.save_data)
        self.save_btn.pack(side=tk.LEFT, padx=5)
        self.cancel_btn = ModernButton(btn_row, text="CANCEL", font=('Segoe UI', 9, 'bold'), bg="#333", fg="white", hover_bg="#444", width=10, relief="flat", command=self.cancel_edit)

        table_f = tk.Frame(main_content, bg="#1e1e1e")
        table_f.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(table_f, columns=('P', 'U', 'PW', 'E'), show='headings', selectmode="extended")
        for col, head in zip(self.tree['columns'], ['PLATFORM', 'USERNAME', 'PASSWORD', 'NOTES']):
            self.tree.heading(col, text=head); self.tree.column(col, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        scroller = ttk.Scrollbar(table_f, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroller.set); scroller.pack(side=tk.RIGHT, fill=tk.Y)
        self.refresh_table()

    def show_settings(self):
        win = tk.Toplevel(self.root)
        win.title("Settings")
        win.geometry("400x300")
        win.configure(bg="#1e1e1e")
        
        tk.Label(win, text="Change Master Password", font=('Segoe UI', 14, 'bold'), bg="#1e1e1e", fg="white").pack(pady=20)
        tk.Label(win, text="New Password:", bg="#1e1e1e", fg="#888").pack()
        new_entry = tk.Entry(win, show="*", font=('Segoe UI', 12), bg="#2d2d2d", fg="white", relief="flat")
        new_entry.pack(pady=10, ipady=5, padx=20, fill=tk.X)
        
        def commit():
            new_p = new_entry.get()
            if len(new_p) < 4:
                messagebox.showerror("Error", "Password too short")
                return
            if main.change_master_password(self.master_password, new_p):
                self.master_password = new_p
                messagebox.showinfo("Success", "Master Password updated!")
                win.destroy()
            else:
                messagebox.showerror("Error", "Failed to update.")

        ModernButton(win, text="UPDATE MASTER PASSWORD", bg="#0078d4", fg="white", hover_bg="#005a9e", relief="flat", command=commit).pack(pady=20, padx=20, fill=tk.X)

    def unlock(self):
        pw = self.master_entry.get()
        if main.get_all_accounts(pw) is not None:
            self.master_password = pw
            self.setup_main_ui()
        else:
            messagebox.showerror("Denied", "Incorrect Password")

    def refresh_table(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        accounts = main.get_all_accounts(self.master_password)
        q = self.search_var.get().lower()
        if accounts:
            for acc in accounts:
                if any(q in str(v).lower() for v in [acc['platform'], acc['username'], acc['extra_info']]):
                    self.tree.insert('', tk.END, iid=acc['id'], values=(acc['platform'], acc['username'], "••••••••••••", acc['extra_info']))

    def gen_pw(self):
        pw = main.generate_password()
        self.entries['password'].delete(0, tk.END)
        self.entries['password'].insert(0, pw)

    def save_data(self):
        d = {k: v.get() for k, v in self.entries.items()}
        if not all([d['platform'], d['username'], d['password']]):
            messagebox.showwarning("Incomplete", "Platform, Username, and Password required.")
            return
        if self.editing_id:
            main.update_account(self.master_password, self.editing_id, d['platform'], d['username'], d['password'], d['extra'])
            self.cancel_edit()
        else:
            main.add_account(self.master_password, d['platform'], d['username'], d['password'], d['extra'])
            for v in self.entries.values(): v.delete(0, tk.END)
        self.refresh_table(); messagebox.showinfo("Success", "Vault Updated!")

    def load_edit_data(self):
        sel = self.tree.selection()
        if not sel: return
        acc_id = int(sel[0]); self.editing_id = acc_id
        target = next((a for a in main.get_all_accounts(self.master_password) if a['id'] == acc_id), None)
        if target:
            for k, v in zip(['platform','username','password','extra'], [target['platform'], target['username'], target['password'], target['extra_info']]):
                self.entries[k].delete(0, tk.END); self.entries[k].insert(0, v or "")
            self.input_label.config(text="EDITING ACCOUNT ID: " + str(acc_id), fg="#ff9800")
            self.save_btn.config(text="UPDATE ACCOUNT", bg="#ff9800", hover_bg="#e68a00")
            self.cancel_btn.pack(side=tk.LEFT, padx=5)

    def cancel_edit(self):
        self.editing_id = None
        self.input_label.config(text="ADD NEW ACCOUNT", fg="#0078d4")
        self.save_btn.config(text="SAVE ACCOUNT", bg="#0078d4", hover_bg="#005a9e")
        self.cancel_btn.pack_forget()
        for v in self.entries.values(): v.delete(0, tk.END)

    def copy_pw(self):
        sel = self.tree.selection()
        if not sel: return
        target = next((a for a in main.get_all_accounts(self.master_password) if a['id'] == int(sel[0])), None)
        if target: self.root.clipboard_clear(); self.root.clipboard_append(target['password']); messagebox.showinfo("Copied", "Copied to clipboard!")

    def delete_data(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selection Required", "Please select one or more accounts to delete.")
            return

        confirm_msg = f"Are you sure you want to permanently delete {len(sel)} account(s)?"
        if messagebox.askyesno("Confirm Batch Delete", confirm_msg):
            for item in sel:
                main.delete_account(int(item))
            self.refresh_table()
            messagebox.showinfo("Success", f"Successfully deleted {len(sel)} account(s).")

    def export_data(self):
        accounts = main.get_all_accounts(self.master_password)
        if not accounts:
            messagebox.showinfo("Empty", "No accounts to export.")
            return
            
        file_path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Encrypted Vault", "*.json")])
        if file_path:
            try:
                # Prepare data list
                export_list = []
                for acc in accounts:
                    export_list.append({
                        "platform": acc['platform'],
                        "username": acc['username'],
                        "password": acc['password'],
                        "extra_info": acc['extra_info']
                    })
                
                # Convert to JSON string and ENCRYPT
                json_data = json.dumps(export_list).encode()
                cipher = main.get_cipher(self.master_password)
                encrypted_data = cipher.encrypt(json_data)
                
                # Save as a JSON object containing the encrypted blob
                with open(file_path, 'w') as f:
                    json.dump({"secure_vault": encrypted_data.decode()}, f)
                    
                messagebox.showinfo("Success", f"Encrypted backup saved to {file_path}\n\nNote: This file is SECURE and can only be opened with your current Master Password.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export: {e}")

    def import_data(self):
        file_path = filedialog.askopenfilename(filetypes=[("Vault Backup", "*.json")])
        if not file_path: return
        
        try:
            with open(file_path, 'r') as f:
                outer_data = json.load(f)
            
            # Check if it's an encrypted backup
            if "secure_vault" in outer_data:
                encrypted_blob = outer_data["secure_vault"].encode()
                cipher = main.get_cipher(self.master_password)
                try:
                    decrypted_json = cipher.decrypt(encrypted_blob).decode()
                    data = json.loads(decrypted_json)
                except Exception:
                    messagebox.showerror("Error", "Could not decrypt backup. Is this backup from a different Master Password?")
                    return
            else:
                # Fallback for old unencrypted files (optional, but good for migration)
                if not messagebox.askyesno("Warning", "This backup is UNENCRYPTED. Do you still want to import it?"):
                    return
                data = outer_data
                
            if not isinstance(data, list):
                messagebox.showerror("Error", "Invalid data format inside backup.")
                return
                
            count = 0
            for item in data:
                platform = item.get('platform', 'Imported')
                username = item.get('username', 'N/A')
                password = item.get('password', '')
                extra = item.get('extra_info', '') or item.get('extra', '')
                
                if platform and username and password:
                    main.add_account(self.master_password, platform, username, password, extra)
                    count += 1
            
            self.refresh_table()
            messagebox.showinfo("Success", f"Successfully imported {count} accounts.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to import: {e}")

    def clear_window(self):
        for w in self.root.winfo_children(): w.destroy()

if __name__ == "__main__":
    root = tk.Tk(); app = PasswordManagerApp(root); root.mainloop()
