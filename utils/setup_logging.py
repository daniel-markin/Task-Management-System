import os
import logging
import logging.config
import yaml

def setup_logging() -> None:
    cfg_path = os.getenv("LOGGING_CONFIG", "/app/logging.yaml")
    if os.path.exists(cfg_path):
        with open(cfg_path, "r") as f:
            cfg = yaml.safe_load(f)
        logging.config.dictConfig(cfg)
    else:
        logging.basicConfig(level=logging.INFO)
