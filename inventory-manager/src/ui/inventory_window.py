from tkinter import Tk, Frame, Label, Entry, Button, StringVar, END, messagebox, Toplevel, Listbox, filedialog
from tkinter import ttk
from tkinter import Radiobutton
from utils.db import InventoryDB
from typing import List, Tuple
from datetime import date
import os

try:
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.units import inch
except ImportError:
    messagebox.showerror("Missing Dependency", "ReportLab is not installed. Please run 'pip install reportlab' to enable PDF exporting.")

try:
    from tkcalendar import DateEntry
except ImportError:
    messagebox.showerror("Missing Dependency", "tkcalendar is not installed. Please run 'pip install tkcalendar' to enable the calendar feature.")
# Constants for Treeview columns to avoid magic strings/indices
COL_ID = "ID"
COL_NAME = "Name"
COL_QUANTITY = "Quantity"
COL_PRICE = "Price"


class InventoryWindow:
    def __init__(self, master):
        self.master = master
        self.master.title("Inventory Manager")
        self.master.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.db = InventoryDB()
        
        # --- UI Styling ---
        self.style = ttk.Style(self.master)
        self.style.theme_use('clam') # A more modern theme

        # Configure custom styles
        self.style.configure('TFrame', background='#f1f1f1')
        self.style.configure('TLabel', background='#f1f1f1', font=('Helvetica', 11))
        self.style.configure('TButton', font=('Helvetica', 10, 'bold'), padding=5)
        self.style.configure('Treeview', rowheight=25, font=('Helvetica', 10), background="#ffffff")
        self.style.configure('Treeview.Heading', font=('Helvetica', 10, 'bold'))
        self.style.configure('TNotebook', background='#f1f1f1')
        self.style.configure('TNotebook.Tab', font=('Helvetica', 10, 'bold'), padding=[10, 5])
        self.style.map('TNotebook.Tab', background=[('selected', '#d0d0d0')], foreground=[('selected', 'black')])

        # Create a notebook (tabbed interface)
        self.notebook = ttk.Notebook(master)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=10)

        # --- Dashboard Tab ---
        self.dashboard_frame = ttk.Frame(self.notebook, style='TFrame')
        self.notebook.add(self.dashboard_frame, text='Dashboard')
        self.create_dashboard()

        # --- Inventory Management Tab ---
        self.inventory_frame = ttk.Frame(self.notebook, style='TFrame')
        self.notebook.add(self.inventory_frame, text='Inventory Management')
        self.create_inventory_tab()

        # --- New Purchase Tab ---
        self.purchase_frame = ttk.Frame(self.notebook, style='TFrame')
        self.notebook.add(self.purchase_frame, text='New Purchase')
        self.create_purchase_tab()

        # --- Sales History Tab ---
        self.sales_frame = ttk.Frame(self.notebook, style='TFrame')
        self.notebook.add(self.sales_frame, text='Sales History')
        self.create_sales_tab()

        # --- Low Stock Tab ---
        self.low_stock_frame = ttk.Frame(self.notebook, style='TFrame')
        self.notebook.add(self.low_stock_frame, text='Low Stock')
        self.create_low_stock_tab()

        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

    def create_dashboard(self):
        """Creates the widgets for the dashboard tab."""
        # Main frame for dashboard widgets
        dashboard_content = ttk.Frame(self.dashboard_frame, padding="10 10 10 10")
        dashboard_content.pack(fill='both', expand=True)

        # --- Key Metrics Widgets ---
        self.revenue_var = StringVar()
        self.inventory_value_var = StringVar()
        self.low_stock_var = StringVar()

        # Use ttk.LabelFrame for a cleaner look
        revenue_widget = ttk.LabelFrame(dashboard_content, text="Today's Revenue")
        revenue_widget.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        ttk.Label(revenue_widget, textvariable=self.revenue_var, font=("Helvetica", 24, 'bold'), anchor='center').pack(pady=10)

        inventory_value_widget = ttk.LabelFrame(dashboard_content, text="Total Inventory Value")
        inventory_value_widget.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        ttk.Label(inventory_value_widget, textvariable=self.inventory_value_var, font=("Helvetica", 24, 'bold'), anchor='center').pack(pady=10)

        low_stock_widget = ttk.LabelFrame(dashboard_content, text="Low Stock Items (<10)")
        low_stock_widget.grid(row=0, column=2, padx=10, pady=10, sticky="ew")
        ttk.Label(low_stock_widget, textvariable=self.low_stock_var, font=("Helvetica", 24, 'bold'), anchor='center').pack(pady=10)

        # --- Top Selling Items Widget ---
        top_items_frame = ttk.LabelFrame(dashboard_content, text="Top 5 Selling Items")
        top_items_frame.grid(row=1, column=0, columnspan=3, padx=10, pady=10, sticky="nsew")
        self.top_items_tree = ttk.Treeview(top_items_frame, columns=("Item", "Quantity Sold"), show="headings", height=5)
        self.top_items_tree.heading("Item", text="Item")
        self.top_items_tree.heading("Quantity Sold", text="Quantity Sold")
        self.top_items_tree.pack(fill='x', expand=True, padx=5, pady=5)

        # --- Refresh Button ---
        ttk.Button(dashboard_content, text="Refresh Dashboard", command=self.update_dashboard).grid(row=2, column=1, pady=20)

        # Configure grid weights
        dashboard_content.grid_columnconfigure((0, 1, 2), weight=1)
        dashboard_content.grid_rowconfigure(1, weight=1)

        # Initial data load
        self.update_dashboard()

    def update_dashboard(self):
        """Fetches the latest data and updates the dashboard widgets."""
        self.revenue_var.set(f"₹ {self.db.get_todays_revenue():.2f}")
        self.inventory_value_var.set(f"₹ {self.db.get_total_inventory_value():.2f}")
        self.low_stock_var.set(str(self.db.get_low_stock_item_count()))

        # Update top selling items
        for row in self.top_items_tree.get_children():
            self.top_items_tree.delete(row)
        for item in self.db.get_top_selling_items():
            self.top_items_tree.insert("", END, values=item)

    def create_inventory_tab(self):
        """Creates the widgets for the inventory management tab."""
        self.item_name_var = StringVar()
        self.item_quantity_var = StringVar()
        self.item_price_var = StringVar()
        self.search_var = StringVar()
        self.search_var.trace_add('write', lambda *args: self.search_item())

        # Use self.inventory_frame as the parent for these widgets
        entry_frame = ttk.Frame(self.inventory_frame, padding="10 10 10 10")
        entry_frame.pack(fill='x')

        ttk.Label(entry_frame, text="Item Name:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        ttk.Entry(entry_frame, textvariable=self.item_name_var, width=40).grid(row=0, column=1, sticky='ew', padx=5, pady=5)
        ttk.Label(entry_frame, text="Quantity:").grid(row=1, column=0, sticky='w', padx=5, pady=5)
        ttk.Entry(entry_frame, textvariable=self.item_quantity_var).grid(row=1, column=1, sticky='ew', padx=5, pady=5)
        ttk.Label(entry_frame, text="Price:").grid(row=2, column=0, sticky='w', padx=5, pady=5)
        ttk.Entry(entry_frame, textvariable=self.item_price_var).grid(row=2, column=1, sticky='ew', padx=5, pady=5)
        ttk.Button(entry_frame, text="Add Item", command=self.add_item).grid(row=3, column=1, sticky='e', padx=5, pady=10)
        entry_frame.grid_columnconfigure(1, weight=1)

        search_frame = ttk.Frame(self.inventory_frame)
        search_frame.pack(fill='x', padx=10)
        ttk.Label(search_frame, text="Search:").pack(side='left', padx=5)
        ttk.Entry(search_frame, textvariable=self.search_var).pack(side='left', fill='x', expand=True, padx=5)

        self.tree = ttk.Treeview(self.inventory_frame, columns=(COL_ID, COL_NAME, COL_QUANTITY, COL_PRICE), show="headings")
        self.tree.heading(COL_ID, text="ID")
        self.tree.heading(COL_NAME, text="Item Name")
        self.tree.heading(COL_QUANTITY, text="Quantity")
        self.tree.heading(COL_PRICE, text="Price")
        self.tree.pack(fill='both', expand=True, padx=10, pady=5)
        self.load_inventory()

        button_frame = ttk.Frame(self.inventory_frame)
        button_frame.pack(pady=5)
        ttk.Button(button_frame, text="Delete Item", command=self.delete_item).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Update Stock", command=self.update_stock).pack(side='left', padx=5)

    def on_closing(self):
        if messagebox.askokcancel("Quit", "Do you want to quit?"):
            self.db.close()
            self.master.destroy()

    def load_inventory(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for item in self.db.get_all_items():
            self.tree.insert("", END, values=item)

    def add_item(self):
        name = self.item_name_var.get().strip()
        quantity = self.item_quantity_var.get()
        price = self.item_price_var.get()

        # Check if item already exists (case-insensitive)
        all_items = self.db.get_all_items()
        existing_item = next((item for item in all_items if item[1].lower() == name.lower()), None)

        if existing_item:
            response = messagebox.askyesno(
                "Item Exists",
                f"'{name}' already exists in the inventory.\n\nWould you like to update its stock instead?"
            )
            if response:
                # Find and select the item in the treeview, then open update window
                for child in self.tree.get_children():
                    if self.tree.item(child)['values'][0] == existing_item[0]:
                        self.tree.selection_set(child)
                        self.tree.focus(child)
                        self.update_stock()
                        break
            return

        try:
            quantity_val = int(quantity)
            price_val = float(price)
            if not name or quantity_val < 0 or price_val < 0:
                raise ValueError
            self.db.add_item(name, quantity_val, price_val)
            self.load_inventory()
            self.item_name_var.set("")
            self.item_quantity_var.set("")
            self.item_price_var.set("")
        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid item details.")

    def delete_item(self):
        selected_item = self.tree.selection()
        if selected_item:
            for item in selected_item:
                item_id = self.tree.set(item, COL_ID)
                self.db.delete_item(item_id)
            self.load_inventory()
        else:
            messagebox.showwarning("Selection Error", "Please select an item to delete.")

    def update_stock(self):
        selected_item = self.tree.selection()
        if selected_item:
            item_values = self.tree.item(selected_item[0], 'values')
            item_id = item_values[0]
            name = item_values[1]
            quantity = item_values[2]
            price = item_values[3]

            # Create a new Toplevel window for updating
            update_win = Toplevel(self.master)
            update_win.title(f"Update Stock - {name}")

            ttk.Label(update_win, text="Quantity:").grid(row=0, column=0, padx=5, pady=5)
            quantity_var = StringVar(value=str(quantity))
            ttk.Entry(update_win, textvariable=quantity_var).grid(row=0, column=1, padx=5, pady=5)

            ttk.Label(update_win, text="Price:").grid(row=1, column=0, padx=5, pady=5)
            price_var = StringVar(value=str(price))
            ttk.Entry(update_win, textvariable=price_var).grid(row=1, column=1, padx=5, pady=5)

            def save_update():
                new_quantity = quantity_var.get()
                new_price = price_var.get()
                if new_quantity.isdigit() and new_price.replace('.', '', 1).isdigit():
                    self.db.update_item(item_id, int(new_quantity), float(new_price))
                    self.load_inventory()
                    self.item_name_var.set("")
                    self.item_quantity_var.set("")
                    self.item_price_var.set("")
                    update_win.destroy()
                else:
                    messagebox.showerror("Input Error", "Please enter valid quantity and price.")

            ttk.Button(update_win, text="Update", command=save_update).grid(row=2, column=0, columnspan=2, pady=10)
        else:
            messagebox.showwarning("Selection Error", "Please select an item to update.")

    def search_item(self):
        search_term = self.search_var.get().lower()
        for row in self.tree.get_children():
            self.tree.delete(row)
        if not search_term:
            for item in self.db.get_all_items():
                self.tree.insert("", END, values=item)
        else:
            for item in self.db.get_all_items():
                if search_term in item[1].lower():
                    self.tree.insert("", END, values=item)

    def create_sales_tab(self):
        """Creates the widgets for the sales history tab."""
        # --- Filter Frame ---
        filter_frame = ttk.Frame(self.sales_frame)
        filter_frame.pack(pady=5, padx=10, fill='x')

        ttk.Label(filter_frame, text="Filter by Date:").pack(side="left")
        cal = DateEntry(filter_frame, width=12, date_pattern='y-mm-dd', style='TEntry')
        cal.pack(side="left", padx=5)

        def populate_sales(sales_data, report_date=None):
            """Clears the tree and populates it with new sales data."""
            for row in tree.get_children():
                tree.delete(row)
            for sale_id, customer_name, sale_time, payment_method, total, transaction_uuid in sales_data:
                tree.insert("", END, values=(sale_id, customer_name, sale_time, payment_method, f"{total:.2f}", "View"), tags=(sale_id, transaction_uuid))
            # Update the export button to use the currently displayed data
            export_button.config(command=lambda: self.export_sales_to_pdf(tree.get_children(), report_date=report_date))

        def filter_sales():
            selected_date_obj = cal.get_date()
            filtered_sales = self.db.get_sales_transactions_by_date(selected_date_obj.strftime("%Y-%m-%d"))
            populate_sales(filtered_sales, report_date=selected_date_obj)

        def reset_filter():
            all_sales = self.db.get_sales_transactions()
            populate_sales(all_sales, report_date=date.today())

        ttk.Button(filter_frame, text="Filter", command=filter_sales).pack(side="left", padx=5)
        ttk.Button(filter_frame, text="Show All", command=reset_filter).pack(side="left")

        # --- Sales Treeview ---
        tree = ttk.Treeview(self.sales_frame, columns=("ID", "Customer", "Time", "Payment", "Total", "View"), show="headings")
        tree.heading("ID", text="Sale ID")
        tree.heading("Customer", text="Customer Name")
        tree.heading("Time", text="Date/Time")
        tree.heading("Payment", text="Payment Method")
        tree.heading("Total", text="Total Amount")
        tree.heading("View", text="View")
        tree.column("ID", width=60, anchor='center')
        tree.pack(fill="both", expand=True, padx=10, pady=5)

        # --- Action Buttons ---
        export_button = ttk.Button(self.sales_frame, text="Export to PDF")
        export_button.pack(pady=5)

        def delete_selected_sale():
            selected_sale = tree.selection()
            if not selected_sale:
                messagebox.showwarning("Selection Error", "Please select a sale to delete.")
                return

            if messagebox.askyesno("Confirm Deletion", "Are you sure you want to delete this sale? This action cannot be undone."):
                # Ask a second question about restocking
                should_restock = messagebox.askyesno("Restock Items?", "Do you want to restock the items from this sale back into inventory?")

                for sale_item in selected_sale:
                    sale_id = tree.item(sale_item, "tags")[0]
                    self.db.delete_sale_transaction(sale_id, restock=should_restock)
                
                # Refresh views
                reset_filter()
                self.load_inventory()
                self.update_dashboard()
                success_message = "The sale has been deleted."
                if should_restock:
                    success_message += " Items have been restocked."
                messagebox.showinfo("Success", success_message)

        # For now, we assume the user is an admin since login is bypassed.
        ttk.Button(self.sales_frame, text="Delete Selected Sale (Admin)", command=delete_selected_sale).pack(pady=5)
        
        def on_tree_click(event):
            item = tree.identify_row(event.y)
            if not item:
                return
            col = tree.identify_column(event.x)
            if col == "#6":  # View column
                transaction_uuid = tree.item(item, "tags")[1]
                details = self.db.get_transaction_details(transaction_uuid)
                details_win = Toplevel(self.sales_frame)
                details_win.title("Transaction Details")
                d_tree = ttk.Treeview(details_win, columns=("Name", "Quantity", "Price", "Total"), show="headings")
                d_tree.heading("Name", text="Item Name")
                d_tree.heading("Quantity", text="Quantity")
                d_tree.heading("Price", text="Unit Price")
                d_tree.heading("Total", text="Total Price")
                d_tree.pack(fill="both", expand=True)
                for d in details:
                    d_tree.insert("", END, values=d)
        tree.bind("<Button-1>", on_tree_click)

        # Initial load
        reset_filter()

    def create_low_stock_tab(self):
        """Creates the widgets for the low stock viewer tab."""
        # --- Filter Frame ---
        filter_frame = ttk.Frame(self.low_stock_frame)
        filter_frame.pack(pady=5, padx=10, fill='x')

        ttk.Label(filter_frame, text="Show items with quantity less than:").pack(side="left")
        threshold_var = StringVar(value="10")
        ttk.Entry(filter_frame, textvariable=threshold_var, width=10).pack(side="left", padx=5)

        tree = ttk.Treeview(self.low_stock_frame, columns=("ID", "Name", "Quantity", "Price"), show="headings")
        tree.heading("ID", text="ID")
        tree.heading("Name", text="Item Name")
        tree.heading("Quantity", text="Quantity")
        tree.heading("Price", text="Price")
        tree.pack(fill="both", expand=True, padx=10, pady=5)

        def show_low_stock():
            for row in tree.get_children():
                tree.delete(row)
            threshold = int(threshold_var.get())
            low_stock_items = [item for item in self.db.get_all_items() if int(item[2]) < threshold]
            for item in low_stock_items:
                tree.insert("", END, values=item)
        ttk.Button(filter_frame, text="Show", command=show_low_stock).pack(side="left", padx=5)

    def export_sales_to_pdf(self, sales_data, report_date=None):
        """Exports the sales history from the treeview to a PDF file."""
        try:
            if report_date is None:
                report_date = date.today()
            
            filename_date_str = report_date.strftime("%Y-%m-%d")
            filepath = filedialog.asksaveasfilename(
                initialfile=f"sales-{filename_date_str}",
                defaultextension=".pdf",
                filetypes=[("PDF Documents", "*.pdf"), ("All Files", "*.*")]
            )
            if not filepath:
                return

            # --- Font Registration for Rupee Symbol ---
            # Register a font that supports the Rupee symbol.
            # We will look for it in the project's assets folder.
            try:
                # Build a robust path from the project's root directory
                project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
                font_path = os.path.join(project_root, 'src', 'assets', 'fonts', 'DejaVuSans.ttf')

                pdfmetrics.registerFont(TTFont('DejaVuSans', font_path))
                FONT_NAME = 'DejaVuSans'
            except Exception:
                messagebox.showwarning("Font Warning", "DejaVuSans.ttf not found in src/assets/fonts/. Rupee symbol may not display correctly.")
                FONT_NAME = 'Helvetica'  # Fallback font


            doc = SimpleDocTemplate(filepath, rightMargin=inch/2, leftMargin=inch/2, topMargin=inch/2, bottomMargin=inch/2)
            styles = getSampleStyleSheet()
            elements = []

            # --- Report Header ---
            title = Paragraph("Sales History Report", styles['h1'])
            elements.append(title)
            
            report_date_str = report_date.strftime('%B %d, %Y')
            subtitle = Paragraph(f"Report for: {report_date_str}", styles['h3'])
            elements.append(subtitle)
            elements.append(Spacer(1, 0.2 * inch))

            # Create a custom style for the summary to ensure font support
            summary_style = ParagraphStyle('Summary', parent=styles['Normal'], fontName=FONT_NAME)

            # --- Summary Section ---
            total_revenue = sum(float(tree.set(item, 'Total')) for item in sales_data)
            total_transactions = len(sales_data)
            
            summary_text = f"<b>Total Revenue:</b> ₹{total_revenue:.2f} | <b>Total Transactions:</b> {total_transactions}"
            summary_paragraph = Paragraph(summary_text, summary_style)
            elements.append(summary_paragraph)
            elements.append(Spacer(1, 0.2 * inch))

            # --- Table Data from Treeview ---
            data = [["Sale ID", "Customer", "Date/Time", "Payment", "Total"]]
            for item in sales_data:
                values = tree.item(item, 'values')
                data.append([values[0], values[1], values[2].split('.')[0], values[3], f"₹{float(values[4]):.2f}"])

            # --- Table Style ---
            table = Table(data, colWidths=[doc.width/5.0]*5)
            style = TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('FONTNAME', (0, 0), (-1, -1), FONT_NAME), # Use the registered font
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                # Zebra striping for rows
                ('BACKGROUND', (0, 1), (-1, -1), colors.whitesmoke),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.aliceblue, colors.whitesmoke]),
            ])
            table.setStyle(style)
            elements.append(table)
            doc.build(elements)
            messagebox.showinfo("Export Successful", f"Sales report saved to {filepath}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export PDF: {e}")

    def create_purchase_tab(self):
        """Creates the widgets for the new purchase tab."""
        purchase_win = self.purchase_frame
        items = self.db.get_all_items()
        cart = []  # List of (item_id, name, quantity, price, purchase_qty)

        ttk.Label(purchase_win, text="Customer Name:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.purchase_customer_var = StringVar()
        ttk.Entry(purchase_win, textvariable=self.purchase_customer_var).grid(row=0, column=1, columnspan=2, sticky='ew', padx=5, pady=5)

        # Payment method
        ttk.Label(purchase_win, text="Payment Method:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.purchase_payment_var = StringVar(value="Cash")
        payment_frame = ttk.Frame(purchase_win)
        payment_frame.grid(row=1, column=1, columnspan=2, sticky="w")
        ttk.Radiobutton(payment_frame, text="Cash", variable=self.purchase_payment_var, value="Cash").pack(side="left")
        ttk.Radiobutton(payment_frame, text="UPI", variable=self.purchase_payment_var, value="UPI").pack(side="left", padx=10)

        ttk.Label(purchase_win, text="Select Item:").grid(row=2, column=0, sticky='w', padx=5, pady=5)
        self.purchase_item_var = StringVar()
        self.item_combobox = ttk.Combobox(purchase_win, textvariable=self.purchase_item_var)
        self.item_combobox.grid(row=2, column=1, columnspan=2, sticky='ew', padx=5, pady=5)

        ttk.Label(self.purchase_frame, text="Quantity:").grid(row=3, column=0, sticky='w', padx=5, pady=5)
        self.purchase_qty_var = StringVar()
        self.purchase_qty_entry = ttk.Entry(self.purchase_frame, textvariable=self.purchase_qty_var)
        self.purchase_qty_entry.grid(row=3, column=1, sticky='ew', padx=5, pady=5)

        cart_tree = ttk.Treeview(self.purchase_frame, columns=("Name", "Quantity", "Price", "Total"), show="headings")
        cart_tree.heading("Name", text="Item Name")
        cart_tree.heading("Quantity", text="Quantity")
        cart_tree.heading("Price", text="Unit Price")
        cart_tree.heading("Total", text="Total Price")
        cart_tree.grid(row=4, column=0, columnspan=3, sticky='nsew', padx=5, pady=5)

        def add_to_cart():
            display_name = self.purchase_item_var.get().strip()
            name = display_name.split(' (Stock:')[0]
            if not name:
                messagebox.showerror("Input Error", "Please enter an item name.")
                return

            # If item does not exist, prompt to add it
            if name not in [item[1] for item in self.db.get_all_items()]:
                response = messagebox.askyesnocancel("Item Not Found", f"'{name}' is not in the inventory.\n\n- Click 'Yes' to add it to the permanent inventory.\n- Click 'No' to sell it as a one-off item for this transaction only.")
                if response is True: # Yes
                    self.add_item_from_purchase_flow(name)
                elif response is False: # No
                    self.add_one_off_item_to_cart(name, cart, cart_tree)
                # If Cancel, do nothing
                return

            # Refresh local item list before proceeding
            current_items = self.db.get_all_items()
            current_item_names = [item[1] for item in current_items]
            idx = current_item_names.index(name)
            item = current_items[idx]
            try:
                purchase_qty = int(self.purchase_qty_var.get())
                if purchase_qty <= 0 or purchase_qty > int(item[2]):
                    raise ValueError
            except ValueError:
                messagebox.showerror("Input Error", f"Enter a valid quantity (1-{item[2]}).")
                return
            cart.append((item[0], purchase_qty, float(item[3])))
            cart_tree.insert("", END, values=(item[1], purchase_qty, item[3], purchase_qty * float(item[3])))
            self.purchase_qty_var.set("")
            self.purchase_item_var.set("")

        ttk.Button(self.purchase_frame, text="Add to Cart", command=add_to_cart).grid(row=3, column=2, padx=5, pady=5)

        def finalize_purchase():
            customer_name = self.purchase_customer_var.get().strip()
            if not customer_name:
                messagebox.showerror("Input Error", "Please enter the customer name.")
                return
            if not cart:
                messagebox.showerror("Cart Empty", "Add at least one item to the cart.")
                return
            try:
                payment_method = self.purchase_payment_var.get()
                self.db.record_transaction(customer_name, cart, payment_method)
                self.load_inventory()
                self.update_dashboard()
                cart.clear()
                for i in cart_tree.get_children():
                    cart_tree.delete(i)
                self.purchase_customer_var.set("")
                messagebox.showinfo("Purchase Complete", f"Purchase for {customer_name} recorded and inventory updated.")
            except Exception as e:
                messagebox.showerror("Database Error", f"Failed to record purchase: {e}")

        ttk.Button(self.purchase_frame, text="Finalize Purchase", command=finalize_purchase).grid(row=5, column=0, columnspan=3, pady=5)
        self.purchase_frame.grid_columnconfigure(1, weight=1)
        self.purchase_frame.grid_rowconfigure(4, weight=1)
        
        def update_combobox_suggestions(event):
            # Ignore arrow keys to allow navigation in the dropdown
            if event.keysym in ("Down", "Up", "Return", "Escape", "BackSpace"):
                return

            all_items = self.db.get_all_items()
            all_item_display_names = [f"{item[1]} (Stock: {item[2]})" for item in all_items]
            typed = self.purchase_item_var.get().lower()
            
            if not typed:
                self.item_combobox['values'] = all_item_display_names
                return

            matching_items = [item for item in all_items if typed in item[1].lower()]
            matches_display = [f"{item[1]} (Stock: {item[2]})" for item in matching_items]
            self.item_combobox['values'] = matches_display
            
            if matches_display:
                # This forces the dropdown to open, showing the suggestions
                self.item_combobox.event_generate('<Down>')

        self.item_combobox.bind('<KeyRelease>', update_combobox_suggestions)

        def on_item_select(event):
            # Move focus to the quantity field after an item is selected
            self.purchase_qty_entry.focus_set()

        self.item_combobox.bind('<<ComboboxSelected>>', on_item_select)
        
        def on_combobox_focus_in(event):
            # Select all text when the user clicks back into the combobox
            self.item_combobox.selection_range(0, 'end')

        self.item_combobox.bind('<FocusIn>', on_combobox_focus_in)

    def on_tab_changed(self, event):
        """Handle actions when a tab is selected."""
        selected_tab_text = self.notebook.tab(self.notebook.select(), "text")
        if selected_tab_text == "New Purchase":
            self.refresh_purchase_tab_items()

    def refresh_purchase_tab_items(self):
        """Refreshes the item list in the New Purchase combobox."""
        all_item_display_names = [f"{item[1]} (Stock: {item[2]})" for item in self.db.get_all_items()]
        self.item_combobox['values'] = all_item_display_names

    def add_item_from_purchase_flow(self, name):
        """Opens a window to add a new item during a purchase."""
        add_win = Toplevel(self.master)
        add_win.title("Add New Item")
        add_win.transient(self.master)
        add_win.grab_set()

        ttk.Label(add_win, text="Name:").grid(row=0, column=0, padx=5, pady=5)
        name_var = StringVar(value=name)
        ttk.Entry(add_win, textvariable=name_var, state='readonly').grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(add_win, text="Quantity:").grid(row=1, column=0, padx=5, pady=5)
        quantity_var = StringVar()
        ttk.Entry(add_win, textvariable=quantity_var).grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(add_win, text="Price:").grid(row=2, column=0, padx=5, pady=5)
        price_var = StringVar()
        ttk.Entry(add_win, textvariable=price_var).grid(row=2, column=1, padx=5, pady=5)

        def save_new_item():
            try:
                quantity = int(quantity_var.get())
                price = float(price_var.get())
                if quantity < 0 or price < 0:
                    raise ValueError
                
                self.db.add_item(name, quantity, price)
                self.load_inventory() # Refresh the main inventory list
                self.update_dashboard() # Refresh dashboard metrics
                messagebox.showinfo("Success", f"'{name}' has been added to inventory. You can now add it to the cart.", parent=add_win)
                add_win.destroy()
            except ValueError:
                messagebox.showerror("Input Error", "Please enter a valid quantity and price.", parent=add_win)

        ttk.Button(add_win, text="Add Item", command=save_new_item).grid(row=3, column=0, columnspan=2, pady=10)