import tempfile
import unittest
from pathlib import Path
from unittest.mock import DEFAULT, Mock, call, patch

from OpenGL import GL
from PIL import Image
from PyQt6.QtWidgets import QApplication

from src.screensaver_window import LEDMatrixWidget


class TextureUploadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_odd_width_rgb_image_uploads_without_row_padding(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            image_path = Path(temp_dir) / "odd-width.png"
            image = Image.new("RGB", (3, 2), (20, 40, 60))
            image.putpixel((0, 1), (80, 100, 120))
            image.save(image_path)

            widget = LEDMatrixWidget({"image_path": str(image_path)}, None)
            with patch.multiple(
                GL,
                glGetIntegerv=DEFAULT,
                glGenTextures=DEFAULT,
                glBindTexture=DEFAULT,
                glPixelStorei=DEFAULT,
                glTexParameteri=DEFAULT,
                glTexImage2D=DEFAULT,
                glGenerateMipmap=DEFAULT,
            ) as gl:
                gl["glGetIntegerv"].return_value = 4096
                gl["glGenTextures"].return_value = 1
                upload = Mock()
                upload.attach_mock(gl["glPixelStorei"], "pixel_store")
                upload.attach_mock(gl["glTexImage2D"], "texture_image")
                widget.load_image_texture()

            self.assertEqual(upload.mock_calls[0], call.pixel_store(GL.GL_UNPACK_ALIGNMENT, 1))
            gl["glTexImage2D"].assert_called_once()
            args = gl["glTexImage2D"].call_args.args
            self.assertEqual(args[:8], (
                GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, 3, 2, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE,
            ))
            self.assertEqual(args[8].tobytes(), image.convert("RGBA").tobytes())
