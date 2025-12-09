class InventoryController:
    def __init__(self, inventory_window):
        self.inventory_window = inventory_window
        self.items = {}

    def add_item(self, name, quantity, price):
        if name in self.items:
            self.items[name].quantity += quantity
        else:
            from src.models.item import Item
            self.items[name] = Item(name, quantity, price)
        self.inventory_window.update_item_list(self.items)

    def update_stock(self, name, quantity):
        if name in self.items:
            self.items[name].quantity += quantity
            self.inventory_window.update_item_list(self.items)

    def view_low_stock(self, threshold):
        low_stock_items = {name: item for name, item in self.items.items() if item.quantity < threshold}
        self.inventory_window.display_low_stock(low_stock_items)

    def track_sales(self, name, quantity):
        if name in self.items and self.items[name].quantity >= quantity:
            self.items[name].quantity -= quantity
            self.inventory_window.update_item_list(self.items)
            return self.items[name].price * quantity
        return 0