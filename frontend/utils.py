from pathlib import Path
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).parent


TEMPLATES_DIR = BASE_DIR / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


STATIC_DIR = BASE_DIR / "static"