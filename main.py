from abc import ABC, abstractmethod
from datetime import datetime

class Asset(ABC):
    def __init__(self, asset_id, name, purchase_value, purchase_year, condition="Good"):
        self.asset_id = asset_id
        self.name = name
        self.__purchase_value = purchase_value
        self.purchase_year = purchase_year
        self.condition = condition
        self.allocated_to = None

    @property   
    def purchase_value(self):
        return self.__purchase_value

    @abstractmethod
    def calculate_depreciation(self, year):
        pass    

    def straight_line(self, rate, year):
         years = max(0, year - self.purchase_year)
         return self.purchase_value * min(1, rate * years) 


    def __add__(self, other):
        if isinstance(other, Asset):
            return self.purchase_value + other.purchase_value

        if isinstance(other, (int, float)):
            return self.purchase_value + other

        return NotImplemented

    __radd__ = __add__

    def __str__(self):
        dept = self.allocated_to.name if self.allocated_to else "Unallocated"

        return (f"[{self.asset_id}] {self.name} | {self.purchase_value} | "
                f"{self.purchase_year} | {self.condition} | {dept}")   

class ICTEquipment(Asset):

    def calculate_depreciation(self, year):
        return self.straight_line(0.25, year)

class Furniture(Asset):

    def calculate_depreciation(self, year):
        return self.straight_line(0.10, year)

class Vehicle(Asset):

    def calculate_depreciation(self, year):
        return self.straight_line(0.20, year)   

class Department:

    def __init__(self, name):
        self.name = name
        self.assets = []

    def allocate(self, asset):
        if asset.allocated_to:
            raise Exception("Asset already allocated.")

        asset.allocated_to = self
        self.assets.append(asset)

    def transfer(self, asset, target):
        if asset not in self.assets:
            raise Exception("Asset not in this department.")

        self.assets.remove(asset)
        asset.allocated_to = None
        target.allocate(asset)    

class AssetManagementSystem:

    def __init__(self):
        self.assets = []

    def register_asset(self, asset):
        self.assets.append(asset)

    def search(self, keyword):
        return [
            a for a in self.assets
            if keyword.lower() in a.name.lower()
        ]

    def generate_reports(self, year=None):
        year = year or datetime.now().year

        print("ASSET INVENTORY")

        for a in self.assets:
            print(a)

        print(f"DEPRECIATION REPORT ({year})")

        for a in self.assets:
            dep = a.calculate_depreciation(year)

            print(
                f"{a.name}: {dep:.2f} | "
                f"Book value: {a.purchase_value - dep:.2f}"
            )                 

if __name__ == "__main__":

    system = AssetManagementSystem()

    laptop = ICTEquipment("ICT001", "Dell Laptop", 1800000, 2024)
    desk = Furniture("FUR001", "Office Desk", 250000, 2022)
    van = Vehicle("VEH001", "Toyota Hiace", 45000000, 2023)

    for a in (laptop, desk, van):
        system.register_asset(a)

    ict = Department("ICT")
    admin = Department("Administration")

    ict.allocate(laptop)
    admin.allocate(desk)

    ict.transfer(laptop, admin)
    # ict.allocate(laptop)

    print("Laptop + desk:", laptop + desk)
    print([a.name for a in system.search("desk")])

    system.generate_reports()




    

