from app.infrastructure.config import get_settings
from app.infrastructure.seeding import run_seed

if __name__ == "__main__":
    run_seed(get_settings())
    print("seed: справочники загружены")
