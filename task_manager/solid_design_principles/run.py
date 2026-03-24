from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import uuid
import time


ADD_COEFFICIENT_DIFFICULTY = ADD_COEFFICIENT_WORK_VOLUME = 0.1
GET_COEFFICIENT_DIFFICULTY = GET_COEFFICIENT_WORK_VOLUME = 0.15
UPDATE_COEFFICIENT_DIFFICULTY = UPDATE_COEFFICIENT_WORK_VOLUME = 0.2
DELETE_COEFFICIENT_DIFFICULTY = DELETE_COEFFICIENT_WORK_VOLUME = 0.25
LIST_ALL_COEFFICIENT_DIFFICULTY = LIST_ALL_COEFFICIENT_WORK_VOLUME = 0.3

class Product:
    def __init__(self, name: str, price: float, quantity: int):
        self.id: str = str(uuid.uuid4())
        self.name = name
        self.price = price
        self.quantity = quantity

    def __repr__(self) -> str:
        return (f"Product(id={self.id!r}, name={self.name!r}, "
                f"price={self.price}, quantity={self.quantity})")


class IProductRepository(ABC):
    @abstractmethod
    def add(self, product: Product) -> None: pass

    @abstractmethod
    def get(self, product_id: str) -> Optional[Product]: pass

    @abstractmethod
    def update(self, product: Product) -> None: pass

    @abstractmethod
    def delete(self, product_id: str) -> None: pass

    @abstractmethod
    def list_all(self) -> List[Product]: pass


class InMemoryProductRepository(IProductRepository):
    def __init__(self, difficulty: int = 1, work_volume: int = 1):
        self._store: Dict[str, Product] = {}
        self._difficulty = difficulty
        self._work_volume = work_volume

    def add(self, product: Product) -> None:
        time.sleep((ADD_COEFFICIENT_DIFFICULTY * self._difficulty) + (ADD_COEFFICIENT_WORK_VOLUME * self._work_volume))
        self._store[product.id] = product

    def get(self, product_id: str) -> Optional[Product]:
        time.sleep((GET_COEFFICIENT_DIFFICULTY * self._difficulty) + (GET_COEFFICIENT_WORK_VOLUME * self._work_volume))
        return self._store.get(product_id)

    def update(self, product: Product) -> None:
        if product.id not in self._store:
            raise KeyError(f"Product {product.id} not found")
        time.sleep((UPDATE_COEFFICIENT_DIFFICULTY * self._difficulty) + (UPDATE_COEFFICIENT_WORK_VOLUME * self._work_volume))
        self._store[product.id] = product

    def delete(self, product_id: str) -> None:
        if product_id not in self._store:
            raise KeyError(f"Product {product_id} not found")
        time.sleep((DELETE_COEFFICIENT_DIFFICULTY * self._difficulty) + (DELETE_COEFFICIENT_WORK_VOLUME * self._work_volume))
        del self._store[product_id]

    def list_all(self) -> List[Product]:
        time.sleep((LIST_ALL_COEFFICIENT_DIFFICULTY * self._difficulty) + (LIST_ALL_COEFFICIENT_WORK_VOLUME * self._work_volume))
        return list(self._store.values())


class SqliteProductRepository(IProductRepository):
    def __init__(self, db_path: str = ":memory:"):
        import sqlite3
        self.conn = sqlite3.connect(db_path)
        self._init_schema()

    def _init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS product (
                        id TEXT PRIMARY KEY,
                        name TEXT,
                        price REAL,
                        quantity INTEGER)""")
        self.conn.commit()

    def add(self, product: Product) -> None:
        cur = self.conn.cursor()
        cur.execute(
            "INSERT INTO product (id, name, price, quantity) VALUES (?, ?, ?, ?)",
            (product.id, product.name, product.price, product.quantity)
        )
        self.conn.commit()

    def get(self, product_id: str) -> Optional[Product]:
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, price, quantity FROM product WHERE id=?", (product_id,))
        row = cur.fetchone()
        return Product(row[1], row[2], row[3]) if row else None

    def update(self, product: Product) -> None:
        cur = self.conn.cursor()
        cur.execute(
            "UPDATE product SET name=?, price=?, quantity=? WHERE id=?",
            (product.name, product.price, product.quantity, product.id)
        )
        self.conn.commit()

    def delete(self, product_id: str) -> None:
        cur = self.conn.cursor()
        cur.execute("DELETE FROM product WHERE id=?", (product_id,))
        self.conn.commit()

    def list_all(self) -> List[Product]:
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, price, quantity FROM product")
        return [Product(row[1], row[2], row[3]) for row in cur.fetchall()]


class ICreateProduct(ABC):
    @abstractmethod
    def create(self, name: str, price: float, quantity: int) -> Product: pass

class IReadProduct(ABC):
    @abstractmethod
    def read(self, product_id: str) -> Optional[Product]: pass

class IUpdateProduct(ABC):
    @abstractmethod
    def update(self, product_id: str, **kwargs) -> Product: pass

class IDeleteProduct(ABC):
    @abstractmethod
    def delete(self, product_id: str) -> None: pass

class IListProducts(ABC):
    @abstractmethod
    def list_all(self) -> List[Product]: pass


class ProductService(ICreateProduct, IReadProduct, IUpdateProduct,
                     IDeleteProduct, IListProducts):
    def __init__(self, repository: IProductRepository):
        self.repo = repository

    def create(self, name: str, price: float, quantity: int) -> Product:
        product = Product(name, price, quantity)
        self.repo.add(product)
        return product

    def read(self, product_id: str) -> Optional[Product]:
        return self.repo.get(product_id)

    def update(self, product_id: str, **kwargs) -> Product:
        product = self.repo.get(product_id)
        if not product:
            raise KeyError(f"Product {product_id} not found")
        for key, value in kwargs.items():
            if hasattr(product, key):
                setattr(product, key, value)
        self.repo.update(product)
        return product

    def delete(self, product_id: str) -> None:
        self.repo.delete(product_id)

    def list_all(self) -> List[Product]:
        return self.repo.list_all()


async def run_solid_design_principles(difficulty: int = 1, work_volume: int = 1) -> None:
    repo = InMemoryProductRepository(difficulty=difficulty, work_volume=work_volume)

    service = ProductService(repo)

    p1 = service.create("Apple iPhone", 999.99, 10)
    p2 = service.create("Samsung Galaxy", 849.50, 15)

    print("Read:", service.read(p1.id))

    service.update(p1.id, price=950.00, quantity=12)

    print("All products:", service.list_all())

    service.delete(p2.id)
    print("After delete:", service.list_all())