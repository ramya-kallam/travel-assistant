from supabase import create_client
from .config import settings

# Initialize Supabase client using settings from backend_app.core.config
sb = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)

__all__ = ["sb"]
