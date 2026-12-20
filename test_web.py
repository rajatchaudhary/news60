"""Offline web workflow checks. No media renderers or speech services run here."""
import base64
from io import BytesIO, StringIO
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

from streamlit.testing.v1 import AppTest

import matchday
import sources
import web_studio as studio
import web_auth


def reports(*args):
    return ([dict(link=f"https://www.bbc.com/{i}", title=f"Report {i}",
                  source="BBC Sport", section=section, summary="One sentence. Another sentence.",
                  date="2026-12-19T11:00:00+05:30", photos=[])
             for i, section in enumerate(["Cricket", "World", "India"])], [])


def app():
    return AppTest.from_file(str(Path(__file__).with_name("streamlit_app.py"))).run(timeout=12)


class BrowserTest(TestCase):
    def test_long_slides_keep_exact_caption_boundaries(self):
        for hosted in (True, False):
            manifest = StringIO()
            counts = [1001, 2, 497]
            for i, count in enumerate(counts):
                matchday.m.write_slide(manifest, i, count, hosted)
            lines = manifest.getvalue().splitlines()
            frames = []
            for name, duration in zip(lines[::2], lines[1::2]):
                ticks = round(float(duration.split()[1])*25)
                self.assertTrue(0 < ticks <= (10 if hosted else 1500))
                frames.extend([name]*ticks)
            self.assertEqual(frames, [f"file '{i}.png'" for i, n in enumerate(counts) for _ in range(n)])
            if not hosted:
                self.assertEqual(len(lines), 2*len(counts))

    def test_web_encoder_limits_both_frame_queues(self):
        for audio_filter in (None, "atempo=1"):
            with patch.object(matchday.e, "run") as run, patch.object(Path, "replace"):
                matchday.m.encode_reel(Path("frames.txt"), Path("audio.wav"), Path("out.mp4"),
                                       "fps=25", True, audio_filter)
                args = run.call_args.args
                first_input = args.index("-i")
                self.assertEqual(args[first_input-2:first_input], ("-threads", "1"))
                self.assertEqual(args[args.index("libx264")+1:args.index("libx264")+3], ("-threads", "1"))
                self.assertIn("zerolatency", args)
                self.assertEqual(args[args.index("-t")+1], "60")
                self.assertEqual("-af" in args, bool(audio_filter))

    def setUp(self):
        patch.object(web_auth, "require_access", return_value="tester@example.org").start()
        for target, replacement in [(sources, "fetch"), (matchday, "export"), (studio, "preview")]:
            mock = patch.object(target, replacement).start()
            mock.side_effect = reports if target is sources else AssertionError("Unexpected media request")
        self.addCleanup(patch.stopall)

    def test_select_reorder_edit_and_review(self):
        page = app()
        for _ in range(2):
            next(b for b in page.button if b.label == "Add story").click().run()
        page.button(key="edit").click().run()
        items = page.session_state["stories"]
        uid = items[1].uid
        page.button(key="up_" + uid).click().run()
        self.assertEqual(items[0].uid, uid)
        with patch.object(sources, "drafts", return_value=["First draft.", "Second draft."]):
            page.button(key="build").click().run()
            page.button(key="replace_drafts").click().run()
        self.assertEqual(page.text_area[0].value, "First draft.")
        page.text_area[0].set_value("Custom first line. Second thought.").run()
        page.button(key="split_" + uid).click().run()
        page.button(key="to_export").click().run()
        self.assertFalse(page.button(key="create").disabled)
        page.segmented_control(key="mode").set_value("Voiceover").run()
        self.assertTrue(page.button(key="create").disabled)
        page.pills(key="formats").set_value(["Post"]).run()
        self.assertFalse(page.button(key="create").disabled)
        page.button(key="back").click().run()
        self.assertEqual(page.text_area[0].value, "Custom first line.\nSecond thought.")
        self.assertFalse(page.exception)
        self.assertFalse(app().session_state["stories"])

    def test_custom_photo_and_mock_download(self):
        page = app()
        page.button(key="custom").click().run()
        page.text_input(key="custom_title").set_value("Local story")
        page.text_area(key="custom_draft").set_value("Custom draft.")
        fixture = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
        page.file_uploader[0].upload("tiny.png", fixture, "image/png")
        page.button(key="add_custom").click().run()
        item = page.session_state["stories"][0]
        self.assertEqual(item.picks, [0])
        page.button(key=f"pick_{item.uid}_0").click().run()
        self.assertFalse(item.picks)
        page.button(key=f"cover_{item.uid}_0").click().run()
        self.assertEqual(item.picks, [0])
        page.button(key="to_export").click().run()
        files = {"sample-a.txt": b"test", "sample-b.txt": b"test"}
        with patch.object(studio, "create_files", return_value=files), patch.object(studio, "archive") as pack:
            page.button(key="create").click().run()
            pack.assert_not_called()
        self.assertFalse(page.exception)
        self.assertEqual(len(page.get("download_button")), 3)
        with ZipFile(BytesIO(studio.archive(page.session_state["downloads"]))) as bundle:
            self.assertEqual(bundle.namelist(), list(files))

    def test_web_workspace_cleanup(self):
        item = studio.custom_story("Test", "India", "Text.")
        folders = []

        def fake_export(*args, workspace):
            folders.append(workspace)
            self.assertEqual(args[8], {item.row["link"]: []})
            return workspace

        with patch.object(matchday, "export", side_effect=fake_export):
            studio.create_files([item], ["Post"], matchday.MODE, "Rise", lambda text: None)
        self.assertFalse(folders[0].exists())
