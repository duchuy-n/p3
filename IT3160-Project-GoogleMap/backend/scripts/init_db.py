"""
Database initialization script
Creates tables and default admin user
"""
import logging
import sys
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.database import init_database
from app.services.auth import create_admin_user
from app.config import get_settings


def main():
    """Initialize database and create default admin"""
    logger.info("=== Initializing PathFinding Database ===")
    
    # Initialize tables
    logger.info("Creating database tables...")
    init_database()
    
    # Create default admin user
    settings = get_settings()
    logger.info("Creating default admin user: %s", settings.default_admin_username)
    success = create_admin_user(
        username=settings.default_admin_username,
        password=settings.default_admin_password,
        role="admin"
    )
    
    if success:
        logger.info("Admin user created successfully (username: %s)", settings.default_admin_username)
        logger.warning("IMPORTANT: Change the default password in production!")
    else:
        logger.info("Admin user already exists")
    
    logger.info("=== Database initialization complete ===")


if __name__ == "__main__":
    main()