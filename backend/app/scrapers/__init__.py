from . import computrabajo, linkedin
from .base import SiteBlocked

# Fuentes que se pueden leer automáticamente. OCC e Indeed usan un reto de
# Cloudflare contra programas automáticos: sus vacantes se importan a mano.
AUTOMATICAS = {
    "computrabajo": computrabajo.search,
    "linkedin": linkedin.search,
}

__all__ = ["AUTOMATICAS", "SiteBlocked"]
