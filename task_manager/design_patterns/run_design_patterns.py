from __future__ import annotations
from abc import ABC, abstractmethod
import copy
import time

IMPROVE_COEFFICIENT_1 = 0.1
IMPROVE_COEFFICIENT_2 = 0.15
BUILDER_COEFFICIENT_1 = 0.2
BUILDER_COEFFICIENT_2 = 0.25
BUILDER_COEFFICIENT_3 = 0.3
DO_SOMETHING_COEFFICIENT_1 = 0.05
ANOTHER_D0_SOMETHING_COEFFICIENT = 0.3
PROCESS_COEFFICIENT_1 = 0.15
PROCESS_COEFFICIENT_2 = 0.2
VISIT_SOMETHING_COEFFICIENT_1 = 0.35
VISIT_SOMETHING_COEFFICIENT_2 = 0.1
DO_SOMETHING_COEFFICIENT_2 = 0.2
DO_SOMETHING_COEFFICIENT_3 = 0.1
DO_SOMETHING_COEFFICIENT_4 = 0.05


class Product(ABC): 
    @abstractmethod
    def improve(self) -> str:
        pass
    
    @abstractmethod
    def price(self) -> int:
        pass

    @abstractmethod
    def description(self) -> str:
        pass


class ProductTypeA(Product):
    def __init__(self, description: str = "Basic Product", price: int = 7, difficulty: int = 1) -> None:
        self._description = description
        self._price = price
        self.parts: list[str] = []
        self._difficulty = difficulty
        
    def improve(self) -> str:
        time.sleep(IMPROVE_COEFFICIENT_1 * self._difficulty)
        return "Improving Product Type A."
    
    def add(self, part: str) -> None:
        self.parts.append(part)

    def show_parts(self) -> None:
        print(f"Product parts: {', '.join(self.parts)}")

    def price(self) -> int:
        return 7
    
    def description(self) -> str:
        return "Basic Product"
    
    def do_something(self) -> str:
        time.sleep(DO_SOMETHING_COEFFICIENT_1 * self._difficulty)
        return "doing something"
    
    def __str__(self) -> str:
        return f"Product Type A. Description: {self._description}, Price: {self._price}"
    

class ProductTypeB(Product):
    def __init__(self, difficulty: int = 1):
        self._difficulty = difficulty

    def improve(self) -> str:
        time.sleep(IMPROVE_COEFFICIENT_2 * self._difficulty)
        return "Improving Product Type B."
    
    def price(self) -> int:
        return 6
    
    def description(self) -> str:
        return "Advanced Product"
    

class Creator(ABC):
    @abstractmethod
    def create_product(self) -> Product:
        pass

    def improve_product(self) -> str:
        product = self.create_product()
        result = f"The creator is engaged with {product.improve()}"
        return result


class CreatorTypeA(Creator):
    def __init__(self, difficulty: int = 1):
        self._difficulty = difficulty

    def create_product(self) -> Product:
        return ProductTypeA(difficulty=self._difficulty)
    
    
class CreatorTypeB(Creator):
    def __init__(self, difficulty: int = 1):
        self._difficulty = difficulty
        
    def create_product(self) -> Product:
        return ProductTypeB(difficulty=self._difficulty)
    

def factory_client_code(creator: Creator) -> None:
    print(creator.improve_product())


class Builder(ABC):
    @abstractmethod
    def build_part1(self) -> None:
        pass

    @abstractmethod
    def build_part2(self) -> None:
        pass

    @abstractmethod
    def build_part3(self) -> None:
        pass


class ProductBuilder(Builder):
    def __init__(self, difficulty: int = 1) -> None:
        self.restart()
        self._difficulty = difficulty

    def restart(self) -> None:
        self._product = ProductTypeA()
         
    def build_part1(self) -> None:
        time.sleep(BUILDER_COEFFICIENT_1 * self._difficulty)
        self._product.add("part1")

    def build_part2(self) -> None:
        time.sleep(BUILDER_COEFFICIENT_2 * self._difficulty)
        self._product.add("part2")

    def build_part3(self) -> None:
        time.sleep(BUILDER_COEFFICIENT_3 * self._difficulty)
        self._product.add("part3")

    def take_product(self) -> ProductTypeA:
        product = self._product
        self.restart()
        return product


class Director:
    def __init__(self) -> None:
        self._builder = None

    @property
    def builder(self) -> Builder:
        return self._builder

    @builder.setter
    def builder(self, builder: Builder) -> None:
        self._builder = builder

    def build_simple_product(self) -> None:
        if not self._builder:
            raise ValueError("Builder not set")
        self.builder.build_part1()

    def build_complex_product(self) -> None:
        if not self._builder:
            raise ValueError("Builder not set")
        self.builder.build_part1()
        self.builder.build_part2()
        self.builder.build_part3()


class Prototype:
    def __init__(self):
        self._objects = {}

    def store_object(self, name, obj):
        self._objects[name] = obj

    def delete_object(self, name):
        if name in self._objects:
            del self._objects[name]

    def clone(self, name, **attrs):
        if name not in self._objects:
            raise ValueError(f"Object with name '{name}' is not stored.")
        object = copy.deepcopy(self._objects[name])
        object.__dict__.update(attrs)
        return object 


class AnotherProduct:
    def __init__(self, difficulty: int = 1) -> None:
        self._difficulty = difficulty

    def do_something_different(self) -> str:
        time.sleep(ANOTHER_D0_SOMETHING_COEFFICIENT * self._difficulty)
        return "doing something different"


class ProductAdapter(ProductTypeA):
    def __init__(self, another_product: AnotherProduct) -> None:
        self._another_product = another_product

    def do_something(self):
        return f"Product Adapter: {self._another_product.do_something_different()}"

def adapter_client_code(product: ProductTypeA) -> None:
    print(product.do_something())


class ProductDecorator(Product):
    def __init__(self, product: Product) -> None:
        self._product = product

    def price(self) -> int:
        return self._product.price()
    
    def description(self):
        return self._product.description()
    

class ConcreteProductDecorator1(ProductDecorator):
    def __init__(self, product: Product, difficulty: int = 1) -> None:
        super().__init__(product=product)
        self._difficulty = difficulty

    def price(self) -> int:
        return self._product.price() + 3
    
    def description(self):
        return f"{self._product.description()} something new"
    
    def improve(self) -> str:
        time.sleep(IMPROVE_COEFFICIENT_1 * self._difficulty)
        return "Improving product one way"


class ConcreteProductDecorator2(ProductDecorator):
    def __init__(self, product: Product, difficulty: int = 1) -> None:
        super().__init__(product=product)
        self._difficulty = difficulty

    def price(self) -> int:
        return self._product.price() + 5
    
    def description(self):
        return f"{self._product.description()} something very new"
    
    def improve(self) -> str:
        time.sleep(IMPROVE_COEFFICIENT_2 * self._difficulty)
        return "Improving product another way"
    

def decorator_client_code(product: Product) -> None:
    print(f"Description: {product.description()}")
    print(f"Price: {product.price()}")


class ProductFacade:
    def __init__(self, product_type_a: ProductTypeA, product_type_b: ProductTypeB) -> None:
        self._product_type_a = product_type_a
        self._product_type_b = product_type_b


    def join_products(self) -> str:
        results = []
        results.append(self._product_type_a.description())
        results.append(self._product_type_b.description())
        return ";".join(results)


def facade_client_code(facade: ProductFacade) -> None:
    print(facade.join_products())
    
 
class Context:
    def __init__(self, strategy: ProductStrategy) -> None:
        self._strategy = strategy

    @property
    def strategy(self) -> ProductStrategy:
        return self._strategy

    @strategy.setter
    def strategy(self, strategy: ProductStrategy) -> None:
        self._strategy = strategy

    def do_something(self) -> None:
        self._strategy.process()

class ProductStrategy(ABC):
    @abstractmethod
    def process(self) -> None:
        pass

class ProductStrategyA(ProductStrategy):
    def __init__(self, difficulty: int = 1) -> None:
        self._difficulty = difficulty

    def process(self):
        time.sleep(PROCESS_COEFFICIENT_1 * self._difficulty)

class ProductStrategyB(ProductStrategy):
    def __init__(self, difficulty: int = 1) -> None:
        self._difficulty = difficulty

    def process(self):
        time.sleep(PROCESS_COEFFICIENT_2 * self._difficulty)


class Visitor(ABC):
    @abstractmethod
    def visit_something1(self) -> None:
        pass

    @abstractmethod
    def visit_something2(self) -> None:
        pass

class VisitorA(Visitor):
    def __init__(self, difficulty: int = 1) -> None:
        self._difficulty = difficulty

    def visit_something1(self, component: ComponentA) -> None:
        time.sleep(VISIT_SOMETHING_COEFFICIENT_1 * self._difficulty)

    def visit_something2(self, component: ComponentB) -> None:
        time.sleep(VISIT_SOMETHING_COEFFICIENT_2 * self._difficulty)

class VisitorB(Visitor):
    def __init__(self, difficulty: int = 1) -> None:
        self._difficulty = difficulty
        
    def visit_something1(self, component: ComponentA) -> None:
        time.sleep(VISIT_SOMETHING_COEFFICIENT_1 * self._difficulty)

    def visit_something2(self, component: ComponentB) -> None:
        time.sleep(VISIT_SOMETHING_COEFFICIENT_2 * self._difficulty)

class Component(ABC):
    @abstractmethod
    def get(self, visitor: Visitor) -> None:
        pass

class ComponentA(Component):
    def __init__(self, name: str, price: int) -> None:
        self.name = name
        self.price = price

    def get(self, visitor: Visitor) -> None:
        visitor.visit_something1(self)

class ComponentB(Component):
    def __init__(self, name: str) -> None:
        self.name = name
        self.components: list[Component] = []
    
    def add(self, component: Component) -> None:
        self.components.append(component)

    def get(self, visitor: Visitor) -> None:
        visitor.visit_something2(self)
        for component in self.components:
            component.get(visitor)

def visitor_client_code(components: list[Component], visitor: Visitor) -> None:
    for component in components:
        component.get(visitor)


class Workflow(ABC):
    def template_method(self) -> None:
        self.do_something1()
        self.do_something2()
        self.do_something3()
        self.do_something4()

    def do_something1(self) -> None:
        pass

    def do_something2(self) -> None:
        pass

    def do_something3(self) -> None:
        pass

    def do_something4(self) -> None:
        pass

class Workflow1(Workflow):
    def __init__(self, difficulty: int = 1):
        self._difficulty = difficulty

    def do_something2(self) -> None:
        time.sleep(DO_SOMETHING_COEFFICIENT_2 * self._difficulty)

    def do_something4(self) -> None:
        time.sleep(DO_SOMETHING_COEFFICIENT_4 * self._difficulty)

class Workflow2(Workflow):
    def __init__(self, difficulty: int = 1):
        self._difficulty = difficulty

    def do_something3(self) -> None:
        time.sleep(DO_SOMETHING_COEFFICIENT_3 * self._difficulty)

def template_client_code(workflow: Workflow) -> None:
    workflow.template_method()
    

async def run_design_patterns(difficulty: int = 1) -> None:
    # Factory Method
    factory_client_code(CreatorTypeA(difficulty=difficulty))
    factory_client_code(CreatorTypeB(difficulty=difficulty))

    # Builder
    director = Director()
    builder = ProductBuilder(difficulty=difficulty)
    director.builder = builder

    director.build_simple_product()
    simple_product = builder.take_product()
    simple_product.show_parts()

    director.build_complex_product()
    complex_product = builder.take_product()
    complex_product.show_parts()

    builder.build_part1()
    builder.build_part3()
    custom_product = builder.take_product()
    custom_product.show_parts()

    # Prototype
    prototype = Prototype()
    example_product = ProductTypeA(description="Product Type A", price=5)
    prototype.store_object("example_product", example_product)

    cloned_product = prototype.clone("example_product")
    print(f"Cloned product: {cloned_product}")

    # Adapter
    product_type_a = ProductTypeA(difficulty=difficulty)
    adapter_client_code(product_type_a)

    another_product = AnotherProduct(difficulty=difficulty)
    adapter = ProductAdapter(another_product)
    adapter_client_code(adapter)

    # Decorator
    basic_product = ProductTypeA(difficulty=difficulty)
    advanced_product = ConcreteProductDecorator1(product=basic_product, difficulty=difficulty)
    decorator_client_code(advanced_product)

    very_advanced_product = ConcreteProductDecorator2(product=advanced_product,  difficulty=difficulty)
    decorator_client_code(very_advanced_product)

    # Facade
    product_a = ProductTypeA(difficulty=difficulty)
    product_b = ProductTypeB(difficulty=difficulty)
    joined_products = ProductFacade(product_a, product_b)
    facade_client_code(joined_products)

    # Strategy
    context = Context(ProductStrategyA(difficulty=difficulty))
    context.do_something()

    context.strategy = ProductStrategyB(difficulty=difficulty)
    context.do_something()

    # Visitor
    componentA1 = ComponentA(name="componentA1", price=5)
    componentA2 = ComponentA(name="componentA2", price=7)
    componentB1 = ComponentB(name="componentB1")
    componentB1.add(componentA1)
    componentB1.add(componentA2)

    componentB2 = ComponentB(name="componentB2")
    componentB2.add(componentB1)
    componentB2.add(ComponentA(name="componentA3", price=15))

    components = [componentB2]
    visitorA = VisitorA(difficulty=difficulty)
    visitor_client_code(components, visitorA)

    visitorB = VisitorB(difficulty=difficulty)
    visitor_client_code(components, visitorB)

    # Template method
    template_client_code(Workflow1(difficulty=difficulty))
    template_client_code(Workflow2(difficulty=difficulty))