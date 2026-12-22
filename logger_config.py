import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


# =========================================================
# LOG DIRECTORY
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(
    parents=True,
    exist_ok=True
)


LOG_FILE = LOG_DIR / "chatbot.log"


# =========================================================
# LOGGER
# =========================================================

logger = logging.getLogger("rag_chatbot")

logger.setLevel(logging.INFO)


# Prevent duplicate handlers if the module is reloaded
if not logger.handlers:

    # -----------------------------------------------------
    # FILE HANDLER
    # -----------------------------------------------------

    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8"
    )


    # -----------------------------------------------------
    # FORMAT
    # -----------------------------------------------------

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )


    file_handler.setFormatter(
        formatter
    )


    logger.addHandler(
        file_handler
    )


    # -----------------------------------------------------
    # CONSOLE HANDLER
    # -----------------------------------------------------
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(
    parents=True,
    exist_ok=True
)

LOG_FILE = LOG_DIR / "chatbot.log"


logger = logging.getLogger(
    "rag_chatbot"
)

logger.setLevel(
    logging.INFO
)


if not logger.handlers:

    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )

    formatter = logging.Formatter(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(message)s"
    )

    file_handler.setFormatter(
        formatter
    )

    logger.addHandler(
        file_handler
    )

    console_handler = (
        logging.StreamHandler()
    )

    console_handler.setFormatter(
        formatter
    )

    logger.addHandler(
        console_handler
    )
    console_handler = logging.StreamHandler()

    console_handler.setFormatter(
        formatter
    )

    logger.addHandler(
        console_handler
    )