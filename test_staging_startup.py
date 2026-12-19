import json
import os
import tempfile
import unittest
from unittest.mock import patch

from build_staging import application_factory, staging_path


class Startup(unittest.TestCase):
    def test_missing_disk(self):
        with patch.dict(os.environ, {}, clear=True), patch("os.path.ismount",return_value=False), patch("pathlib.Path.read_text",return_value=""):
            with self.assertRaises(RuntimeError):
                staging_path()

    def test_existing_render_command(self):
        from gunicorn.util import import_app
        from google.oauth2 import id_token
        from google.auth.transport.requests import Request
        app = import_app("build_staging:application")
        self.addCleanup(application_factory.cache_clear)
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,{},clear=True), patch("build_staging.staging_path",return_value=folder+"/db"):
            def call(path):
                status=[]
                content=b"".join(app({"PATH_INFO":path,"REQUEST_METHOD":"GET"},lambda s,h: status.append(s)))
                self.assertEqual(status,["200 OK"])
                return content
            result=json.loads(call("/health"))
            self.assertFalse(result["checkout_configured"])
            self.assertEqual(result["storage"],"mounted")
            self.assertIn(b"Test garage",call("/"))
            self.assertFalse(json.loads(call("/api/build/session"))["account"])
