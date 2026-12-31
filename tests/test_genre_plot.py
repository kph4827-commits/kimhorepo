import unittest
from video_engine.genre_plot import generate_plot,scene_schedule
from video_engine.storyboard import shot_at

class GenrePlotTests(unittest.TestCase):
    def args(self):
        return dict(protagonist="Mira",ally="Ren",setting="cliffside town",goal="find a lost compass",
                    obstacle="a confusing map",duration=17.3)
    def test_genre_and_continuity(self):
        plots=[generate_plot(g,**self.args()) for g in ("action","mystery","comedy")]
        self.assertEqual(len({p.scenes[0].shot.name for p in plots}),3)
        for p in plots:
            self.assertEqual(len(p.scenes),5)
            self.assertAlmostEqual(p.compiled.duration,17.3)
            self.assertEqual(p.compiled.final_facts["plot_state"],"closed")
            self.assertIn("lost compass",p.descriptions[0])
    def test_schedule(self):
        p=generate_plot("mystery",**self.args())
        rows=list(scene_schedule(p))
        self.assertEqual(rows[0][0],0)
        self.assertAlmostEqual(rows[-1][0]+rows[-1][1],17.3)
        self.assertEqual(shot_at(p.compiled.shots,rows[2][0]+.1)[0],rows[2][2].shot)
    def test_determinism_validation(self):
        self.assertEqual(generate_plot("action",**self.args()),generate_plot("action",**self.args()))
        with self.assertRaises(ValueError):generate_plot("unknown",**self.args())
        opts=self.args();opts["ally"]="Mira"
        with self.assertRaises(ValueError):generate_plot("action",**opts)
