from tkinter import Tk
from ui.inventory_window import InventoryWindow
from ui.login_window import LoginWindow # Keep for easy re-enabling

def main():
    root = Tk()

    # --- To disable login for testing, uncomment the block below ---

    # Hello Guys
    root.title("Inventory Manager")
    InventoryWindow(root)
    
    # --- To re-enable login, comment out the block above and uncomment the block below ---
    # def on_login_success():
    #     for widget in root.winfo_children():
    #         widget.destroy()
    #     root.title("Inventory Manager")
    #     InventoryWindow(root)
    #
    # LoginWindow(root, on_login_success)
    root.mainloop()

if __name__ == "__main__":
    main()