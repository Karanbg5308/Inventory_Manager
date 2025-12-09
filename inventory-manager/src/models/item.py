class Item:
    def __init__(self, name, quantity, price):
        self.name = name
        self.quantity = quantity
        self.price = price

    def update_stock(self, amount):
        self.quantity += amount

    def calculate_sales(self, sold_quantity):
        if sold_quantity > self.quantity:
            raise ValueError("Not enough stock to complete the sale.")
        self.quantity -= sold_quantity
        return sold_quantity * self.price

    def is_low_stock(self, threshold=5):
        return self.quantity < threshold

    def __str__(self):
        return f"Item(name={self.name}, quantity={self.quantity}, price={self.price})"