"""
Evaluation Harness
10 reproducible test scenarios with expected outcomes and baseline comparison.
"""

from typing import Optional

SCENARIOS = [
    {
        "id": 1,
        "name": "python_simple_functions",
        "language": "python",
        "filename": "math_utils.py",
        "seed": 42,
        "description": "Simple Python utility functions with docstrings",
        "code": '''"""Math utility module for common calculations."""

def add(a: int, b: int) -> int:
    """Add two integers and return the result."""
    return a + b

def subtract(a: int, b: int) -> int:
    """Subtract b from a."""
    return a - b

def multiply(a: float, b: float) -> float:
    """Multiply two numbers."""
    return a * b

def divide(a: float, b: float) -> float:
    """Divide a by b. Raises ZeroDivisionError if b is 0."""
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero")
    return a / b
''',
        "expected": {"min_functions": 4, "parse_success": True, "coverage_min": 100},
    },
    {
        "id": 2,
        "name": "python_class_with_methods",
        "language": "python",
        "filename": "user_model.py",
        "seed": 100,
        "description": "Python class with multiple methods",
        "code": '''"""User model for authentication system."""
from datetime import datetime

class User:
    """Represents an authenticated user in the system."""

    def __init__(self, username: str, email: str, role: str = "user"):
        """Initialize a new User instance."""
        self.username = username
        self.email = email
        self.role = role
        self.created_at = datetime.utcnow()
        self.is_active = True

    def activate(self) -> bool:
        """Activate the user account."""
        self.is_active = True
        return True

    def deactivate(self) -> bool:
        """Deactivate the user account."""
        self.is_active = False
        return False

    def to_dict(self) -> dict:
        """Serialize user to dictionary."""
        return {
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
        }
    
    def __repr__(self) -> str:
        return f"User(username={self.username}, role={self.role})"
''',
        "expected": {"min_classes": 1, "parse_success": True, "coverage_min": 80},
    },
    {
        "id": 3,
        "name": "python_no_docstrings",
        "language": "python",
        "filename": "calculator.py",
        "seed": 200,
        "description": "Python functions WITHOUT docstrings (low coverage test)",
        "code": '''def power(base, exponent):
    return base ** exponent

def square_root(n):
    if n < 0:
        raise ValueError("Cannot take sqrt of negative number")
    return n ** 0.5

def factorial(n):
    if n == 0:
        return 1
    return n * factorial(n - 1)

def is_prime(n):
    if n < 2:
        return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return True
''',
        "expected": {"min_functions": 4, "parse_success": True, "coverage_min": 0},
    },
    {
        "id": 4,
        "name": "python_async_functions",
        "language": "python",
        "filename": "api_client.py",
        "seed": 300,
        "description": "Async Python functions",
        "code": '''"""Async API client for external services."""
import asyncio

async def fetch_data(url: str, timeout: int = 30) -> dict:
    """Asynchronously fetch data from a URL."""
    await asyncio.sleep(0.1)  # simulate network
    return {"url": url, "data": "..."}

async def post_data(url: str, payload: dict) -> bool:
    """Post data to a remote endpoint."""
    await asyncio.sleep(0.1)
    return True

async def batch_fetch(urls: list) -> list:
    """Fetch multiple URLs concurrently."""
    tasks = [fetch_data(url) for url in urls]
    return await asyncio.gather(*tasks)
''',
        "expected": {"min_functions": 3, "parse_success": True, "coverage_min": 100},
    },
    {
        "id": 5,
        "name": "javascript_functions",
        "language": "javascript",
        "filename": "utils.js",
        "seed": 400,
        "description": "JavaScript utility functions",
        "code": '''// Utility functions for string manipulation

function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

function truncate(str, maxLength = 100) {
    if (str.length <= maxLength) return str;
    return str.substring(0, maxLength) + "...";
}

const debounce = (func, delay) => {
    let timer;
    return (...args) => {
        clearTimeout(timer);
        timer = setTimeout(() => func(...args), delay);
    };
};

function formatDate(date) {
    return new Intl.DateTimeFormat("en-US").format(date);
}
''',
        "expected": {"min_functions": 3, "parse_success": True},
    },
    {
        "id": 6,
        "name": "javascript_class",
        "language": "javascript",
        "filename": "EventEmitter.js",
        "seed": 500,
        "description": "JavaScript ES6 class",
        "code": '''class EventEmitter {
    constructor() {
        this.listeners = {};
    }

    on(event, callback) {
        if (!this.listeners[event]) {
            this.listeners[event] = [];
        }
        this.listeners[event].push(callback);
        return this;
    }

    emit(event, ...args) {
        if (this.listeners[event]) {
            this.listeners[event].forEach(cb => cb(...args));
        }
        return this;
    }

    off(event, callback) {
        if (this.listeners[event]) {
            this.listeners[event] = this.listeners[event].filter(cb => cb !== callback);
        }
        return this;
    }
}
''',
        "expected": {"min_classes": 1, "parse_success": True},
    },
    {
        "id": 7,
        "name": "python_complex_class",
        "language": "python",
        "filename": "data_pipeline.py",
        "seed": 600,
        "description": "Complex Python class with decorators and type hints",
        "code": '''"""Data processing pipeline."""
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass

@dataclass
class PipelineConfig:
    """Configuration for the data pipeline."""
    batch_size: int = 100
    max_retries: int = 3
    timeout: float = 30.0

class DataPipeline:
    """A configurable data processing pipeline."""

    def __init__(self, config: PipelineConfig):
        """Initialize pipeline with configuration."""
        self.config = config
        self._steps: List[Callable] = []
        self._processed = 0

    def add_step(self, fn: Callable) -> "DataPipeline":
        """Add a processing step to the pipeline."""
        self._steps.append(fn)
        return self

    def process(self, data: List[Dict]) -> List[Dict]:
        """Process data through all pipeline steps."""
        result = data
        for step in self._steps:
            result = [step(item) for item in result]
        self._processed += len(data)
        return result

    @property
    def processed_count(self) -> int:
        """Total number of items processed."""
        return self._processed
''',
        "expected": {"min_classes": 2, "parse_success": True, "coverage_min": 80},
    },
    {
        "id": 8,
        "name": "python_syntax_error",
        "language": "python",
        "filename": "broken.py",
        "seed": 700,
        "description": "EDGE CASE: Python file with syntax error",
        "code": '''def broken_function(:
    return "this will fail"
    
def another():
    pass
''',
        "expected": {"parse_success": False, "is_error_scenario": True},
    },
    {
        "id": 9,
        "name": "python_empty_file",
        "language": "python",
        "filename": "empty.py",
        "seed": 800,
        "description": "EDGE CASE: Empty Python file",
        "code": "# Empty module\n",
        "expected": {"min_functions": 0, "parse_success": True, "coverage_min": 100},
    },
    {
        "id": 10,
        "name": "python_multiclass_module",
        "language": "python",
        "filename": "models.py",
        "seed": 900,
        "description": "Multi-class Python module (comprehensive test)",
        "code": '''"""Database models for the application."""
from typing import Optional, List
from datetime import datetime

class BaseModel:
    """Abstract base class for all models."""

    def __init__(self, id: int):
        """Initialize with unique ID."""
        self.id = id
        self.created_at = datetime.utcnow()

    def save(self) -> bool:
        """Persist model to database."""
        return True

    def delete(self) -> bool:
        """Remove model from database."""
        return True

class Product(BaseModel):
    """Represents a product in the catalog."""

    def __init__(self, id: int, name: str, price: float, stock: int = 0):
        """Initialize a product."""
        super().__init__(id)
        self.name = name
        self.price = price
        self.stock = stock

    def is_available(self) -> bool:
        """Check if product is in stock."""
        return self.stock > 0

    def apply_discount(self, percent: float) -> float:
        """Apply percentage discount and return new price."""
        return self.price * (1 - percent / 100)

class Order(BaseModel):
    """Represents a customer order."""

    def __init__(self, id: int, customer_id: int):
        """Initialize an order for a customer."""
        super().__init__(id)
        self.customer_id = customer_id
        self.items: List[dict] = []
        self.status = "pending"

    def add_item(self, product: Product, quantity: int) -> None:
        """Add a product to the order."""
        self.items.append({"product": product, "quantity": quantity})

    def total(self) -> float:
        """Calculate order total."""
        return sum(i["product"].price * i["quantity"] for i in self.items)

    def complete(self) -> bool:
        """Mark order as completed."""
        self.status = "completed"
        return True
''',
        "expected": {"min_classes": 3, "parse_success": True, "coverage_min": 90},
    },
]


def get_scenario(scenario_id: int) -> Optional[dict]:
    for s in SCENARIOS:
        if s["id"] == scenario_id:
            return s
    return None


def get_scenario_by_name(name: str) -> Optional[dict]:
    for s in SCENARIOS:
        if s["name"] == name:
            return s
    return None
