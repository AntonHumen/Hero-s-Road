import unittest

from layout import DESIGN_H, DESIGN_W, Layout

SIZES = [(1920, 1080), (1280, 720), (1366, 768), (2560, 1440), (2560, 1080), (800, 900), (3840, 2160)]


class LayoutTests(unittest.TestCase):
    def test_design_resolution_center_points_are_identity(self):
        lay = Layout(DESIGN_W, DESIGN_H)
        self.assertEqual(lay.scale, 1.0)
        self.assertEqual(lay.pt(600, 400), (600, 400))
        self.assertEqual(lay.rect(750, 150, 252, 80), (750, 150, 252, 80))

    def test_frame_fills_almost_whole_window(self):
        lay = Layout(DESIGN_W, DESIGN_H)
        self.assertEqual(lay.frame, (29, 21, 1862, 1037))

    def test_frame_is_inside_window_and_centered(self):
        for w, h in SIZES:
            lay = Layout(w, h)
            fx, fy, fw, fh = lay.frame
            self.assertGreaterEqual(fx, 0)
            self.assertGreaterEqual(fy, 0)
            self.assertLessEqual(fx + fw, w)
            self.assertLessEqual(fy + fh, h)
            self.assertAlmostEqual(fx + fw / 2, w / 2, delta=1)
            self.assertAlmostEqual(fy + fh / 2, h / 2, delta=1)

    def test_frame_keeps_same_share_of_screen(self):
        for w, h in SIZES:
            fw, fh = Layout(w, h).frame[2:]
            self.assertAlmostEqual(fw / w, 0.97, delta=0.002)
            self.assertAlmostEqual(fh / h, 0.96, delta=0.002)

    def test_viewport_is_frame_without_panel(self):
        for w, h in SIZES:
            lay = Layout(w, h)
            fx, fy, fw, fh = lay.frame
            vx, vy, vw, vh = lay.viewport
            self.assertEqual(vx, fx + lay.panel[2])
            self.assertEqual((vy, vh), (fy, fh))
            self.assertEqual(vx + vw, fx + fw)
            self.assertGreater(vw, fw // 2)

    def test_panel_content_fits_inside_frame(self):
        for w, h in SIZES:
            lay = Layout(w, h)
            fx, fy, fw, fh = lay.frame
            px, py, pw, ph = lay.panel
            x1, y1 = lay.pt(220, 125, "left")
            x2, y2, rw, rh = lay.rect(360, 680, 100, 100, "left")
            self.assertGreaterEqual(x1, fx)
            self.assertGreaterEqual(y1, fy)
            self.assertLessEqual(x2 + rw, px + pw)
            self.assertLessEqual(y2 + rh, fy + fh)

    def test_content_fits_window(self):
        for w, h in SIZES:
            lay = Layout(w, h)
            x, y, rw, rh = lay.rect(0, 0, DESIGN_W, DESIGN_H)
            self.assertLessEqual(rw, w + 1)
            self.assertLessEqual(rh, h + 1)

    def test_panel_stays_inside_frame_on_the_left(self):
        for w, h in SIZES:
            lay = Layout(w, h)
            fx, fy, fw, fh = lay.frame
            px, py, pw, ph = lay.panel
            self.assertEqual((px, py, ph), (fx, fy, fh))
            self.assertLess(pw, fw)

    def test_anchors_follow_frame_edges(self):
        lay = Layout(2560, 1080)
        fx, _, fw, _ = lay.frame
        self.assertEqual(lay.pt(185, 540, "left")[0], fx)
        self.assertEqual(lay.pt(1735, 540, "right")[0], fx + fw)
        self.assertEqual(lay.pt(960, 540)[0], 1280)

    def test_px_never_zero(self):
        self.assertGreaterEqual(Layout(100, 100).px(1), 1)

    def test_scale_uses_smaller_axis(self):
        self.assertAlmostEqual(Layout(2560, 1080).scale, 1.0)
        self.assertAlmostEqual(Layout(800, 900).scale, 800 / 1920)


if __name__ == "__main__":
    unittest.main()
