import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()

# Load the model at server start so the first search is not slow. Only servers
# import this module; test, migrate and other commands do not load the model.
from matching.embedder import preload  # noqa: E402

preload()
