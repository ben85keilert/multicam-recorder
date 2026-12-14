import shutil
import subprocess

import pytest

from leitstand.kern import pruefen, zuschnitt

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg fehlt")


def test_gedrehtes_video_wird_hochkant(tmp_path):
    """Handys schreiben Hochformat als Querformat mit Drehung in den Metadaten."""
    roh, gedreht, ziel = tmp_path / "a.mp4", tmp_path / "gedreht.mp4", tmp_path / "ziel.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=30",
                    "-t", "1", "-pix_fmt", "yuv420p", str(roh)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-display_rotation", "90", "-i", str(roh), "-c", "copy",
                    str(gedreht)], check=True)
    assert zuschnitt.schreiben(gedreht, ziel, [0, 1, 1, 2, 5], 30) == 5
    probe = pruefen.ffprobe(ziel)
    assert (probe["width"], probe["height"]) == (240, 320)
    assert int(probe["nb_read_frames"]) == 5


def test_fehlendes_bild_im_video_wird_gemeldet(tmp_path):
    roh = tmp_path / "a.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=64x48:rate=30",
                    "-t", "0.2", "-pix_fmt", "yuv420p", str(roh)], check=True)
    with pytest.raises(RuntimeError, match="fehlt im Video"):
        zuschnitt.schreiben(roh, tmp_path / "ziel.mp4", [0, 50], 30)
