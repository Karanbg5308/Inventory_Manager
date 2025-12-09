# Inventory Manager

This is a simple inventory management application built using Python and Tkinter. It allows users to manage their inventory by adding items, updating stock levels, viewing low stock items, and tracking sales.

## Features

- Add new items to the inventory
- Update stock levels for existing items
- View items that are low in stock
- Track sales of items

## Project Structure

```
inventory-manager
├── src
│   ├── main.py                # Entry point of the application
│   ├── ui
│   │   └── inventory_window.py # User interface for the inventory manager
│   ├── models
│   │   └── item.py            # Item model representing inventory items
│   ├── controllers
│   │   └── inventory_controller.py # Business logic for inventory management
│   ├── utils
│   │   └── db.py              # Database utility functions
│   └── types
│       └── __init__.py        # Custom types or enums
├── requirements.txt            # Project dependencies
└── README.md                   # Project documentation
```

## Installation

1. Clone the repository:
   ```
   git clone <repository-url>
   ```
2. Navigate to the project directory:
   ```
   cd inventory-manager
   ```
3. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

## Usage

To run the application, execute the following command:
```
python src/main.py
```

Follow the on-screen instructions to manage your inventory.