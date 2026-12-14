import tkinter as tk
from tkinter import messagebox, ttk
import logging

from backend import (
    authenticate_user,
    delete_password,
    get_user_id,
    list_passwords,
    register_user,
    retrieve_password,
    store_password,
)
from db_setup import setup_database


class PasswordManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Password Manager")
        self.root.geometry("620x520")
        self.root.minsize(520, 440)

        self.user_id = None
        self.master_password = None
        self.password_records = []
        self.password_is_visible = False

        self.root.protocol("WM_DELETE_WINDOW", self.close_app)
        self.show_login()

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_login(self):
        self.clear_window()

        frame = ttk.Frame(self.root, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Connexion", font=("", 16, "bold")).pack(
            pady=(0, 15)
        )

        form = ttk.Frame(frame)
        form.pack()

        ttk.Label(form, text="Nom d'utilisateur").grid(
            row=0, column=0, sticky="w", padx=5, pady=5
        )
        self.username_entry = ttk.Entry(form, width=32)
        self.username_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(form, text="Mot de passe principal").grid(
            row=1, column=0, sticky="w", padx=5, pady=5
        )
        self.master_password_entry = ttk.Entry(form, width=32, show="*")
        self.master_password_entry.grid(row=1, column=1, padx=5, pady=5)

        buttons = ttk.Frame(frame)
        buttons.pack(pady=15)

        ttk.Button(
            buttons,
            text="Se connecter",
            command=self.login,
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons,
            text="Créer un compte",
            command=self.register,
        ).pack(side="left", padx=5)

        self.username_entry.focus_set()

    def register(self):
        username = self.username_entry.get().strip()
        password = self.master_password_entry.get()

        if not username or not password:
            messagebox.showerror(
                "Champs requis",
                "Saisissez un nom d'utilisateur et un mot de passe principal.",
            )
            return

        try:
            if register_user(username, password):
                self.master_password_entry.delete(0, tk.END)
                messagebox.showinfo(
                    "Compte créé",
                    "Compte créé. Vous pouvez maintenant vous connecter.",
                )
            else:
                messagebox.showerror(
                    "Inscription impossible",
                    "Ce nom d'utilisateur existe déjà.",
                )
        except ValueError as exc:
            messagebox.showerror("Données invalides", str(exc))
        except Exception:
            logging.exception("Echec de l'inscription")
            messagebox.showerror(
                "Erreur",
                "Impossible de créer le compte. Consultez la console pour le détail",
            )

    def login(self):
        username = self.username_entry.get().strip()
        password = self.master_password_entry.get()

        if not username or not password:
            messagebox.showerror(
                "Champs requis",
                "Saisissez votre nom d'utilisateur et votre mot de passe principal.",
            )
            return

        try:
            if not authenticate_user(username, password):
                messagebox.showerror(
                    "Connexion impossible",
                    "Nom d'utilisateur ou mot de passe incorrect.",
                )
                return

            self.user_id = get_user_id(username)
            if self.user_id is None:
                messagebox.showerror(
                    "Erreur",
                    "Le compte authentifié est introuvable.",
                )
                return

            self.master_password = password
            self.show_manager()
            self.refresh_password_list()

        except ValueError as exc:
            messagebox.showerror("Données invalides", str(exc))
        except Exception:
            logging.exception("Echec de la connexion")
            messagebox.showerror(
                "Erreur",
                f"Impossible de se connecter. Consultez la console pour le détail",
            )

    def show_manager(self):
        self.clear_window()

        main = ttk.Frame(self.root, padding=15)
        main.pack(fill="both", expand=True)

        header = ttk.Frame(main)
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Gestionnaire de mots de passe",
            font=("", 16, "bold"),
        ).pack(side="left")

        ttk.Button(
            header,
            text="Se déconnecter",
            command=self.logout,
        ).pack(side="right")

        form = ttk.LabelFrame(main, text="Ajouter une entrée", padding=10)
        form.pack(fill="x", pady=12)

        ttk.Label(form, text="Site").grid(row=0, column=0, sticky="w", padx=5, pady=4)
        self.site_entry = ttk.Entry(form, width=28)
        self.site_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=4)

        ttk.Label(form, text="Nom d'utilisateur du site").grid(
            row=1, column=0, sticky="w", padx=5, pady=4
        )
        self.site_username_entry = ttk.Entry(form, width=28)
        self.site_username_entry.grid(row=1, column=1, sticky="ew", padx=5, pady=4)

        ttk.Label(form, text="Mot de passe du site").grid(
            row=2, column=0, sticky="w", padx=5, pady=4
        )
        self.site_password_entry = ttk.Entry(form, width=28, show="*")
        self.site_password_entry.grid(row=2, column=1, sticky="ew", padx=5, pady=4)

        ttk.Button(
            form,
            text="Ajouter",
            command=self.add_password,
        ).grid(row=0, column=2, rowspan=3, padx=10)

        form.columnconfigure(1, weight=1)

        entries_frame = ttk.LabelFrame(main, text="Entrées enregistrées", padding=10)
        entries_frame.pack(fill="both", expand=True)

        list_frame = ttk.Frame(entries_frame)
        list_frame.pack(fill="both", expand=True)

        self.password_listbox = tk.Listbox(list_frame, height=8, exportselection=False)
        self.password_listbox.pack(side="left", fill="both", expand=True)
        self.password_listbox.bind(
            "<<ListboxSelect>>",
            self.on_selection_changed,
        )

        scrollbar = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=self.password_listbox.yview,
        )
        scrollbar.pack(side="right", fill="y")
        self.password_listbox.configure(yscrollcommand=scrollbar.set)

        actions = ttk.Frame(entries_frame)
        actions.pack(fill="x", pady=(10, 0))

        ttk.Button(
            actions,
            text="Afficher / masquer",
            command=self.toggle_selected_password,
        ).pack(side="left", padx=(0, 5))

        ttk.Button(
            actions,
            text="Copier",
            command=self.copy_selected_password,
        ).pack(side="left", padx=5)

        ttk.Button(
            actions,
            text="Supprimer",
            command=self.remove_selected_password,
        ).pack(side="right")

        self.selected_password_var = tk.StringVar(value="Mot de passe : masqué")
        ttk.Label(
            entries_frame,
            textvariable=self.selected_password_var,
        ).pack(anchor="w", pady=(10, 0))

    def refresh_password_list(self):
        try:
            self.password_records = list_passwords(
                self.user_id,
                self.master_password,
            )
            self.password_listbox.delete(0, tk.END)

            for entry in self.password_records:
                self.password_listbox.insert(
                    tk.END,
                    f"{entry['site']} — {entry['site_username']}",
                )

            self.hide_selected_password()

        except Exception:
            logging.exception("Echec du chargement des entrées")
            messagebox.showerror(
                "Erreur",
                f"Impossible de charger la liste. Consultez la console pour le détail",
            )

    def get_selected_record(self):
        selection = self.password_listbox.curselection()
        if not selection:
            messagebox.showwarning(
                "Aucune sélection",
                "Sélectionnez d'abord une entrée.",
            )
            return None

        return self.password_records[selection[0]]

    def add_password(self):
        site = self.site_entry.get().strip()
        site_username = self.site_username_entry.get().strip()
        site_password = self.site_password_entry.get()

        if not site or not site_username or not site_password:
            messagebox.showerror(
                "Champs requis",
                "Renseignez le site, le nom d'utilisateur et le mot de passe.",
            )
            return

        try:
            store_password(
                self.user_id,
                site,
                site_username,
                site_password,
                self.master_password,
            )

            self.site_entry.delete(0, tk.END)
            self.site_username_entry.delete(0, tk.END)
            self.site_password_entry.delete(0, tk.END)

            self.refresh_password_list()
            messagebox.showinfo("Entrée ajoutée", "L'entrée a été enregistrée.")

        except ValueError as exc:
            messagebox.showerror("Données invalides", str(exc))
        except Exception:
            logging.exception("Echec de l'ajout d'une entrée")
            messagebox.showerror(
                "Erreur",
                f"Impossible d'enregistrer l'entrée. Consultez la console pour le détail",
            )

    def on_selection_changed(self, _event=None):
        self.hide_selected_password()

    def hide_selected_password(self):
        self.password_is_visible = False
        if hasattr(self, "selected_password_var"):
            self.selected_password_var.set("Mot de passe : masqué")

    def toggle_selected_password(self):
        if self.password_is_visible:
            self.hide_selected_password()
            return

        entry = self.get_selected_record()
        if entry is None:
            return

        try:
            password = retrieve_password(
                self.user_id,
                entry["id"],
                self.master_password,
            )
            if password is None:
                messagebox.showerror(
                    "Entrée introuvable",
                    "Cette entrée n'existe plus.",
                )
                self.refresh_password_list()
                return

            self.password_is_visible = True
            self.selected_password_var.set(f"Mot de passe : {password}")

        except ValueError:
            messagebox.showerror(
                "Déchiffrement impossible",
                "Le mot de passe principal est incorrect ou les données sont altérées.",
            )
        except Exception:
            logging.exception("Echec de l'opération sur le mot de passe")
            messagebox.showerror(
                "Erreur",
                f"Impossible de déchiffrer l'entrée. Consultez la console pour le détail",
            )

    def copy_selected_password(self):
        entry = self.get_selected_record()
        if entry is None:
            return

        try:
            password = retrieve_password(
                self.user_id,
                entry["id"],
                self.master_password,
            )
            if password is None:
                messagebox.showerror(
                    "Entrée introuvable",
                    "Cette entrée n'existe plus.",
                )
                self.refresh_password_list()
                return

            self.root.clipboard_clear()
            self.root.clipboard_append(password)
            messagebox.showinfo(
                "Copié",
                "Mot de passe copié dans le presse-papiers.",
            )

        except ValueError:
            messagebox.showerror(
                "Déchiffrement impossible",
                "Le mot de passe principal est incorrect ou les données sont altérées.",
            )
        except Exception:
            logging.exception("Echec de la copie du mot de passe")
            messagebox.showerror(
                "Erreur",
                f"Impossible de copier le mot de passe. Consultez la console pour le détail",
            )

    def remove_selected_password(self):
        entry = self.get_selected_record()
        if entry is None:
            return

        confirmed = messagebox.askyesno(
            "Confirmer la suppression",
            f"Supprimer l'entrée pour « {entry['site']} » ?",
        )
        if not confirmed:
            return

        try:
            if delete_password(self.user_id, entry["id"]):
                self.refresh_password_list()
                messagebox.showinfo("Entrée supprimée", "L'entrée a été supprimée.")
            else:
                messagebox.showerror(
                    "Entrée introuvable",
                    "Cette entrée n'existe plus.",
                )
                self.refresh_password_list()

        except Exception:
            logging.exception("Echec de la suppression d'une entrée")
            messagebox.showerror(
                "Erreur",
                f"Impossible de supprimer l'entrée. Consultez la console pour le détail",
            )

    def logout(self):
        self.user_id = None
        self.master_password = None
        self.password_records = []
        self.show_login()

    def close_app(self):
        self.master_password = None
        self.user_id = None
        self.password_records = []
        self.root.destroy()


if __name__ == "__main__":
    setup_database()
    root = tk.Tk()
    app = PasswordManagerApp(root)
    root.mainloop()
